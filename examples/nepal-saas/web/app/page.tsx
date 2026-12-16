'use client'
import {useState} from 'react'
export default function Page(){
 const [np,lang]=useState(false), [account,choose]=useState('patan'), [item,edit]=useState('Tea'), [price,cost]=useState('125'), [id,key]=useState(''), [status,show]=useState(''), [busy,lock]=useState(false)
 const l=(en:string,ne:string)=>np?ne:en
 async function send(read:boolean){
   lock(true)
   const requestId=id||crypto.randomUUID()
   key(requestId)
   try{
     const auth=await fetch('/api/demo/'+account,{method:'POST'})
     if(!auth.ok)throw Error()
     const {token}=await auth.json()
     const r=await fetch('/api/orders'+(read?'/'+requestId:''),{
       method:read?'GET':'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},
       body:read?undefined:JSON.stringify({requestId,item,paisa:Math.round(Number(price)*100)})})
     const data=r.ok?await r.json():null
     show(r.status+' · '+(data?(read?l('Found','भेटियो'):r.status===201?l('Created','सिर्जना भयो'):l('Already saved','पहिले नै सुरक्षित छ'))+' · '+data.item+' · NPR '+(data.paisa/100).toFixed(2):
       r.status===409?l('ID used for another order','यो आईडी प्रयोग भइसक्यो'):r.status===403?l('Read only','पढ्न मात्र मिल्छ'):r.status===404?l('Order not found','अर्डर भेटिएन'):l('Check your order','अर्डर जाँच्नुहोस्')))
   }catch{ show(l('Request failed. Retry with the same ID.','फेरि यही आईडी प्रयोग गर्नुहोस्।')) }
   finally{lock(false)}
 }
 return <main lang={np?'ne':'en'}><header>NEPAL / ORDERS <button disabled={busy} onClick={()=>{lang(!np);show('')}}>{np?'English':'नेपाली'}</button></header>
 <h1>{l('Order desk','अर्डर कक्ष')}</h1>
 <fieldset disabled={busy} onChange={()=>show('')}>
 <label>{l('Demo account','डेमो खाता')}<select value={account} onChange={e=>choose(e.target.value)}><option value="patan">Patan</option><option value="banepa">Banepa</option><option value="viewer">{l('Patan · Reader','पाटन · पाठक')}</option></select></label>
 <label>{l('Item','सामान')}<input value={item} maxLength={100} onChange={e=>edit(e.target.value)}/></label>
 <label>{l('Amount (NPR)','रकम (रु.)')}<input type="number" step=".01" min=".01" value={price} onChange={e=>cost(e.target.value)}/></label>
 <button className="primary" onClick={()=>send(false)}>{l('Save order','सुरक्षित गर्नुहोस्')}</button>
 <button disabled={!id} onClick={()=>send(true)}>{l('Look up','खोज्नुहोस्')}</button>
 <button disabled={!id} onClick={()=>{key('');show('')}}>{l('New ID','नयाँ आईडी')}</button></fieldset>
 <p role="status">{busy?'…':status}</p><code>{id}</code></main>
}
