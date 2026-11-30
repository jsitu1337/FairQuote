(function(){
var C={"z":[[5,5,"NY"],[10,27,"MA"],[28,29,"RI"],[30,38,"NH"],[39,49,"ME"],[50,59,"VT"],[60,69,"CT"],[70,89,"NJ"],[100,149,"NY"],[150,196,"PA"],[197,199,"DE"],[200,200,"DC"],[201,201,"VA"],[202,205,"DC"],[206,219,"MD"],[220,246,"VA"],[247,268,"WV"],[270,289,"NC"],[290,299,"SC"],[300,319,"GA"],[320,339,"FL"],[341,342,"FL"],[344,344,"FL"],[346,347,"FL"],[349,349,"FL"],[350,352,"AL"],[354,369,"AL"],[370,385,"TN"],[386,397,"MS"],[398,399,"GA"],[400,427,"KY"],[430,459,"OH"],[460,479,"IN"],[480,499,"MI"],[500,528,"IA"],[530,549,"WI"],[550,567,"MN"],[570,577,"SD"],[580,588,"ND"],[590,599,"MT"],[600,629,"IL"],[630,658,"MO"],[660,679,"KS"],[680,693,"NE"],[700,714,"LA"],[716,729,"AR"],[730,749,"OK"],[750,799,"TX"],[800,816,"CO"],[820,831,"WY"],[832,838,"ID"],[840,847,"UT"],[850,865,"AZ"],[870,884,"NM"],[885,885,"TX"],[889,898,"NV"],[900,961,"CA"],[967,968,"HI"],[970,979,"OR"],[980,994,"WA"],[995,999,"AK"]],"sf":{"CA":1.15,"NY":1.12,"MA":1.2,"RI":1.1,"CT":1.08,"NH":1.05,"VT":1.05,"ME":1.05,"NJ":1.15,"PA":1.04,"DE":1.05,"MD":1.05,"DC":1.2,"VA":1.0,"WV":0.85,"NC":0.97,"SC":0.95,"GA":0.97,"FL":0.98,"AL":0.88,"MS":0.82,"TN":0.93,"KY":0.91,"OH":0.93,"IN":0.92,"MI":0.95,"IL":1.05,"WI":0.96,"MN":1.05,"IA":0.9,"MO":0.95,"AR":0.86,"LA":0.93,"OK":0.88,"TX":0.97,"KS":0.88,"NE":0.92,"SD":0.9,"ND":0.92,"MT":0.98,"WY":0.95,"CO":1.08,"NM":0.92,"AZ":0.97,"UT":0.98,"NV":1.0,"ID":0.97,"WA":1.15,"OR":1.08,"AK":1.25,"HI":1.38},"sn":{"AL":"Alabama","AK":"Alaska","AZ":"Arizona","AR":"Arkansas","CA":"California","CO":"Colorado","CT":"Connecticut","DE":"Delaware","DC":"Washington, DC","FL":"Florida","GA":"Georgia","HI":"Hawaii","ID":"Idaho","IL":"Illinois","IN":"Indiana","IA":"Iowa","KS":"Kansas","KY":"Kentucky","LA":"Louisiana","ME":"Maine","MD":"Maryland","MA":"Massachusetts","MI":"Michigan","MN":"Minnesota","MS":"Mississippi","MO":"Missouri","MT":"Montana","NE":"Nebraska","NV":"Nevada","NH":"New Hampshire","NJ":"New Jersey","NM":"New Mexico","NY":"New York","NC":"North Carolina","ND":"North Dakota","OH":"Ohio","OK":"Oklahoma","OR":"Oregon","PA":"Pennsylvania","RI":"Rhode Island","SC":"South Carolina","SD":"South Dakota","TN":"Tennessee","TX":"Texas","UT":"Utah","VT":"Vermont","VA":"Virginia","WA":"Washington","WV":"West Virginia","WI":"Wisconsin","WY":"Wyoming"},"m":[{"n":"the San Francisco Bay Area","f":1.3,"z":[940,941,943,944,945,946,947,948,949,950,951]},{"n":"the Los Angeles area","f":1.22,"z":[900,901,902,903,904,905,906,907,908,910,911,912,913,914,915,916,917,918]},{"n":"the San Diego area","f":1.18,"z":[919,920,921]},{"n":"the New York City area","f":1.28,"z":[100,101,102,103,104,110,111,112,113,114,116]},{"n":"the Boston area","f":1.25,"z":[21,22,24]},{"n":"the Seattle area","f":1.18,"z":[980,981]},{"n":"the Washington, DC area","f":1.2,"z":[200,202,203,204,205,220,222]},{"n":"the Chicago area","f":1.12,"z":[606,607,608]},{"n":"the Denver area","f":1.08,"z":[802]},{"n":"the Portland, OR area","f":1.1,"z":[972]},{"n":"the Miami area","f":1.08,"z":[330,331,333]},{"n":"the Austin area","f":1.05,"z":[786,787]},{"n":"the Philadelphia area","f":1.1,"z":[190,191]}]};
function area(zip){
 if(!/^\d{5}$/.test(zip))return null;var z3=+zip.slice(0,3),st=null,i;
 for(i=0;i<C.z.length;i++)if(z3>=C.z[i][0]&&z3<=C.z[i][1]){st=C.z[i][2];break}
 if(!st||!C.sn[st])return null;
 for(i=0;i<C.m.length;i++)if(C.m[i].z.indexOf(z3)>-1)return{st:st,f:C.m[i].f,label:C.m[i].n};
 return{st:st,f:C.sf[st]||1,label:C.sn[st]}}
function rnd(v){var s=v<300?5:v<2000?10:v<10000?25:v<50000?100:250;return Math.round(v/s)*s}
function usd(n){return"$"+Math.round(n).toLocaleString("en-US")}
function local(s,a){var f=a?1+(a.f-1)*s.d:1;return{med:rnd(s.med*f),q1:rnd(s.q1*f),q3:rnd(s.q3*f)}}
function load(cb){if(window.__fqd)return cb(window.__fqd);
 fetch("/prices/data.json").then(function(r){return r.json()}).then(function(d){window.__fqd=d;cb(d)}).catch(function(){cb(null)})}
function ev(n,p){try{if(window.gtag)gtag("event",n,p||{})}catch(e){}}
function el(tag,cls,txt){var e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e}
function basis(s,a){return(a?"Estimated for "+a.label+" by adjusting national data for local labor costs. ":"National figures. ")+"Based on "+s.n+" data points ("+s.est+" FairQuote estimates, "+s.real+" member reports). Not a quote."}
window.FQ={area:area,local:local,usd:usd,load:load};
/* ZIP box on guide pages */
document.querySelectorAll(".zipbox").forEach(function(box){
 var f=box.querySelector("form"),inp=box.querySelector("input"),out=box.querySelector(".res");
 f.addEventListener("submit",function(e){e.preventDefault();var zip=inp.value.replace(/\D/g,"").slice(0,5);out.hidden=false;out.textContent="";
  var a=area(zip);if(!a){out.appendChild(el("p","err","Enter a valid 5-digit US ZIP code."));return}
  load(function(d){var s=d&&d.svc[box.dataset.key];if(!s){out.appendChild(el("p","err","Prices are unavailable right now. Please try again later."));return}
   var l=local(s,a);out.appendChild(el("p","big","About "+usd(l.med)+" in "+a.label));
   out.appendChild(el("p",null,"Most jobs run "+usd(l.q1)+" to "+usd(l.q3)+"."));out.appendChild(el("p","muted",basis(s,a)));
   var p=el("p");var x=el("a","btn","Check a quote you received");x.href="/check-quote/?job="+box.dataset.key+"&zip="+zip;p.appendChild(x);
   p.appendChild(document.createTextNode(" "));var y=el("a",null,"Search prices by city in FairQuote");y.href="/#prices/"+box.dataset.key;p.appendChild(y);out.appendChild(p);
   ev("zip_price_shown",{job:box.dataset.key,state:a.st})})})});
/* quote checker */
var qc=document.getElementById("qc");
if(qc)load(function(d){
 var sel=qc.querySelector("select"),zi=qc.querySelector("#qz"),pr=qc.querySelector("#qp"),out=document.getElementById("qres");
 if(!d){out.hidden=false;out.textContent="The checker is unavailable right now. Please try again later.";return}
 d.trades.forEach(function(t){var g=document.createElement("optgroup");g.label=t.t;t.jobs.forEach(function(j){var o=document.createElement("option");o.value=j[0];o.textContent=j[1];g.appendChild(o)});sel.appendChild(g)});
 var q=new URLSearchParams(location.search);if(q.get("job")&&d.svc[q.get("job")])sel.value=q.get("job");if(q.get("zip"))zi.value=q.get("zip").replace(/\D/g,"").slice(0,5);if(q.get("price"))pr.value=q.get("price");
 function run(){out.hidden=false;out.textContent="";
  var price=parseFloat(String(pr.value).replace(/[^0-9.]/g,""));var zip=zi.value.replace(/\D/g,"").slice(0,5);var a=null;
  if(!(price>0&&price<1000000)){out.appendChild(el("p","err","Enter the price you were quoted, for example 2400."));return}
  if(zip){a=area(zip);if(!a){out.appendChild(el("p","err","That ZIP code isn't a valid US ZIP code. Leave it blank to compare with national prices."));return}}
  var s=d.svc[sel.value],l=local(s,a),band,head,advice;
  if(price<0.7*l.q1){band="Much lower than typical";advice="A quote this far below typical can be a good deal, but check what is included: scope, materials, permits and warranty. Make sure the contractor is licensed and insured."}
  else if(price<l.q1){band="Lower than typical";advice="This is below the usual range. Ask what is included and whether anything could be added later."}
  else if(price<=l.q3){band="Typical";advice="This is in line with what most jobs cost. Confirm what is included and compare it with one more written quote."}
  else if(price<=1.3*l.q3){band="Higher than typical";advice="This is above the usual range. Ask for an itemized breakdown of labor, parts and permits, and get at least one more written quote."}
  else{band="Much higher than typical";advice="This is well above what most jobs cost in our data. Ask what is driving the price and get two more written quotes. Some jobs do cost more because of hard access, premium materials or rush work."}
  out.appendChild(el("p","big",band));
  out.appendChild(el("p",null,"Your "+usd(price)+" quote for "+s.ph.toLowerCase()+(a?" in "+a.label:"")+" compares with a typical price of about "+usd(l.med)+". Most jobs run "+usd(l.q1)+" to "+usd(l.q3)+"."));
  var lo=Math.min(l.q1*0.5,price*0.9),hi=Math.max(l.q3*1.6,price*1.1),w=hi-lo;function pc(v){return Math.max(0,Math.min(100,(v-lo)/w*100))}
  var bar=el("div","qbar");bar.setAttribute("role","img");bar.setAttribute("aria-label",band+": "+usd(price)+" against a typical range of "+usd(l.q1)+" to "+usd(l.q3));
  var z1=el("span","z1"),z2=el("span","z2"),z3=el("span","z3"),mk=el("span","mk"),tg=el("span","tg",usd(price));
  z1.style.left="0";z1.style.width=pc(l.q1)+"%";z2.style.left=pc(l.q1)+"%";z2.style.width=(pc(l.q3)-pc(l.q1))+"%";z3.style.left=pc(l.q3)+"%";z3.style.width=(100-pc(l.q3))+"%";
  mk.style.left=pc(price)+"%";tg.style.left=pc(price)+"%";[z1,z2,z3,mk,tg].forEach(function(n){bar.appendChild(n)});out.appendChild(bar);
  var lab=el("div","qlab");lab.appendChild(el("span",null,"Lower"));lab.appendChild(el("span",null,"Typical: "+usd(l.q1)+" to "+usd(l.q3)));lab.appendChild(el("span",null,"Higher"));out.appendChild(lab);
  out.appendChild(el("p",null,advice));out.appendChild(el("p","muted",basis(s,a)));
  var p=el("p"),b1=el("a","btn","Get quotes from local pros");b1.href="/#prices/"+sel.value;p.appendChild(b1);p.appendChild(document.createTextNode(" "));
  var b2=el("a",null,"Read the "+s.ph.toLowerCase()+" cost guide");b2.href="/prices/"+sel.value+"/";p.appendChild(b2);out.appendChild(p);
  ev("quote_checked",{job:sel.value,verdict:band,state:a?a.st:"none"})}
 qc.addEventListener("submit",function(e){e.preventDefault();run()});
 if(q.get("price")&&(q.get("job")))run()});
})();
