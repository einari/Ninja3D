// every scene fresh (page loaded there) against the same moment after the whole timeline was visited: they must look the same
import puppeteer from 'puppeteer-core';
import { writeFileSync } from 'node:fs';
const out=process.argv[2];
const T=[10,31,42,52,57.5,61,64.5,70,75.5,78.5,81,82.5,88,96,101,103.3,105,107,109,111,112.7,113.5,117,119.8,122.5,126,135,150];
const b=await puppeteer.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist','--mute-audio'],defaultViewport:{width:1000,height:460}});
const w=(ms:number)=>new Promise(r=>setTimeout(r,ms));
const clip={x:501,y:0,width:496,height:380};
const shoot=async(visit:boolean,ts:number[])=>{const c=await b.createBrowserContext();const p=await c.newPage();const res:Record<string,string>={};
 for(const t of ts){ if(!visit||t===ts[0]){await p.goto('about:blank');await p.goto('http://localhost:5190/scrub/#t='+(visit?-20:t),{waitUntil:'load'});await p.waitForFunction('window.scrub',{timeout:30000});await w(2500);
   if(visit)for(const q of T){await p.evaluate(`scrub.seek(${q})`);await w(350);} }
  await p.evaluate(`scrub.seek(${t})`);await w(visit?900:1200);res[t]=await p.screenshot({clip,encoding:'base64'}) as string;}
 return res;};
const third=(k:number)=>T.filter((_,i)=>i%3===k);
const [v,...f]=await Promise.all([shoot(true,T),shoot(false,third(0)),shoot(false,third(1)),shoot(false,third(2))]);
const fresh=Object.assign({},...f);
const p=await b.newPage();
for(const t of T){const d=await p.evaluate(async(x,y)=>{const g=async(s:string)=>{const i=new Image();i.src='data:image/png;base64,'+s;await i.decode();const c=document.createElement('canvas');c.width=i.width;c.height=i.height;const q=c.getContext('2d')!;q.drawImage(i,0,0);return q.getImageData(0,0,i.width,i.height).data};const A=await g(x),B=await g(y);let s=0,n=0;for(let i=0;i<A.length;i+=4){const e=Math.max(Math.abs(A[i]-B[i]),Math.abs(A[i+1]-B[i+1]),Math.abs(A[i+2]-B[i+2]));s+=e;if(e>24)n++;}return [s/(A.length/4),n/(A.length/4)*100]},fresh[t],v[t]);
 console.log(String(t).padStart(6),'mean',d[0].toFixed(2),'far off %',d[1].toFixed(2));writeFileSync(`${out}/lk_${t}_f.png`,Buffer.from(fresh[t],'base64'));writeFileSync(`${out}/lk_${t}_v.png`,Buffer.from(v[t],'base64'));}
await b.close();
