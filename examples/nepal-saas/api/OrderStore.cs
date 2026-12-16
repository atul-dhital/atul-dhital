using Microsoft.Extensions.Caching.Distributed;
using Npgsql;
using System.Text.Json;
using StackExchange.Redis;

public record Order(Guid RequestId,string Item,long Paisa) {
    [System.Text.Json.Serialization.JsonIgnore]
    public bool Valid => RequestId!=Guid.Empty && !string.IsNullOrWhiteSpace(Item)
        && Item.Length<=100 && Paisa is >0 and <=1000000000;
}
public enum Outcome { Created, Replayed, Conflict }
public class OrderStore(NpgsqlDataSource db, IDistributedCache cache) {
    public async Task<Outcome> Add(string tenant,Order order) {
        await using var cmd=db.CreateCommand("""
            INSERT INTO orders(tenant,request_id,item,paisa) VALUES ($1,$2,$3,$4)
            ON CONFLICT (tenant,request_id) DO NOTHING
            """);
        cmd.Parameters.AddWithValue(tenant);
        cmd.Parameters.AddWithValue(order.RequestId);
        cmd.Parameters.AddWithValue(order.Item);
        cmd.Parameters.AddWithValue(order.Paisa);
        if (await cmd.ExecuteNonQueryAsync()==1) return Outcome.Created;
        return await Read(tenant,order.RequestId)==order ? Outcome.Replayed : Outcome.Conflict;
    }
    async Task<Order?> Read(string tenant,Guid id) {
        await using var cmd=db.CreateCommand("SELECT item,paisa FROM orders WHERE tenant=$1 AND request_id=$2");
        cmd.Parameters.AddWithValue(tenant);
        cmd.Parameters.AddWithValue(id);
        await using var row=await cmd.ExecuteReaderAsync();
        return await row.ReadAsync()?new Order(id,row.GetString(0),row.GetInt64(1)):null;
    }
    public async Task<Order?> Find(string tenant,Guid id) {
        var key=$"orders:{tenant}:{id}";
        try {
            if(await cache.GetStringAsync(key) is string hit) return JsonSerializer.Deserialize<Order>(hit);
        } catch(RedisException) { /* PostgreSQL remains authoritative. */ }
        var value=await Read(tenant,id);
        if(value!=null) try {
            await cache.SetStringAsync(key,JsonSerializer.Serialize(value),
                new DistributedCacheEntryOptions { AbsoluteExpirationRelativeToNow=TimeSpan.FromMinutes(2) });
        } catch(RedisException) { /* Cache misses are safe for immutable orders. */ }
        return value;
    }
}
