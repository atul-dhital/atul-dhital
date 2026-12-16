using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Text;
using System.Security.Cryptography;
using Microsoft.IdentityModel.Tokens;
using Npgsql;

var builder = WebApplication.CreateBuilder(args);
string Required(string key) => builder.Configuration[key] ?? throw new InvalidOperationException(key);
var signingKey = new SymmetricSecurityKey(RandomNumberGenerator.GetBytes(32));
builder.Services.AddAuthentication().AddJwtBearer(o => {
    o.MapInboundClaims = false;
    o.TokenValidationParameters = new TokenValidationParameters {
        ValidIssuer="orders-demo", ValidAudience="orders", IssuerSigningKey=signingKey,
        ValidateIssuerSigningKey=true, ValidateLifetime=true, RoleClaimType="role", ClockSkew=TimeSpan.Zero
    };
});
builder.Services.AddAuthorization();
builder.Services.AddOpenApi();
builder.Services.AddSingleton(NpgsqlDataSource.Create(Required("DATABASE")));
builder.Services.AddStackExchangeRedisCache(o => o.Configuration=Required("REDIS"));
builder.Services.AddScoped<OrderStore>();
var app = builder.Build();
await using (var cmd=app.Services.GetRequiredService<NpgsqlDataSource>().CreateCommand("""
    CREATE TABLE IF NOT EXISTS orders (
      tenant text NOT NULL, request_id uuid NOT NULL, item text NOT NULL,
      paisa bigint NOT NULL CHECK(paisa > 0), PRIMARY KEY(tenant,request_id))
    """)) await cmd.ExecuteNonQueryAsync();
app.UseAuthentication();
app.UseAuthorization();
app.MapOpenApi();
app.MapGet("/health", () => Results.Ok());
if (app.Environment.IsDevelopment()) {
    // Fixed fictional demo identities only. Never enable in a public deployment.
    app.MapPost("/demo/{account}", (string account) => {
        var tenant = account switch {"patan" or "viewer" => "patan", "banepa" => "banepa", _ => ""};
        if (tenant=="") return Results.NotFound();
        var claims=new[]{new Claim("tenant",tenant),new Claim("role",account=="viewer"?"reader":"writer")};
        var jwt=new JwtSecurityToken("orders-demo","orders",claims,expires:DateTime.UtcNow.AddMinutes(15),
            signingCredentials:new SigningCredentials(signingKey,SecurityAlgorithms.HmacSha256));
        return Results.Ok(new {token=new JwtSecurityTokenHandler().WriteToken(jwt)});
    });
}
var orders=app.MapGroup("/orders").RequireAuthorization();
orders.MapPost("/", async (Order input, ClaimsPrincipal user, OrderStore store) => {
    if (!input.Valid) return Results.BadRequest();
    var tenant=user.FindFirstValue("tenant")!;
    var result=await store.Add(tenant,input);
    return result switch {
        Outcome.Created => Results.Created($"/orders/{input.RequestId}",input),
        Outcome.Replayed => Results.Ok(input),
        _ => Results.Conflict()
    };
}).RequireAuthorization(p=>p.RequireRole("writer"));
orders.MapGet("/{id:guid}", async (Guid id, ClaimsPrincipal user, OrderStore store) =>
    await store.Find(user.FindFirstValue("tenant")!,id) is Order order ? Results.Ok(order) : Results.NotFound());
app.Run();
