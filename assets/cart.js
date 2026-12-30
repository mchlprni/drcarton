/* Inquiry cart of drcarton.ch and surplus-20: collect lots, then send them by WhatsApp or e-mail.
   Each .btn-add has data-lot (one line for the list) and data-ask (full message if it is the only lot). Words come from data/cart.json. */
(function(){
var d=document,bar=d.getElementById("inquiry-bar");if(!bar)return;
var T=bar.dataset,q=function(s){return bar.querySelector(s)},btns=[].slice.call(d.querySelectorAll(".btn-add")),
panel=q(".cart-panel"),list=q(".cart-list"),toggle=q(".cart-toggle"),count=q("#inquiry-count"),wa=q("#inquire-together"),mail=q("#inquire-together-email");
function isOn(b){return b.getAttribute("aria-pressed")==="true"}
function open(o){panel.hidden=!o;toggle.setAttribute("aria-expanded",String(o));toggle.textContent=o?T.close:T.inquire}
function text(b,c){var x=b.closest(".lot").querySelector(c);return x?x.textContent.replace(/\s+/g," ").trim():""}
function set(b,v){b.setAttribute("aria-pressed",String(v));b.querySelector("span").textContent=v?T.added:T.add;update()}
function item(b){
  var li=d.createElement("li"),t=d.createElement("span"),s=d.createElement("strong"),p=d.createElement("span"),x=d.createElement("button");
  s.textContent=text(b,".lot-size");p.textContent=text(b,".lot-price")||text(b,".lot-total");
  x.type="button";x.className="cart-remove";x.setAttribute("aria-label",T.remove+": "+s.textContent);
  x.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  x.addEventListener("click",function(){set(b,false);(q(".cart-remove")||b).focus()});
  t.append(s,p);li.append(t,x);return li}
function update(){
  var on=btns.filter(isOn),n=on.length;
  bar.hidden=!n;d.body.classList.toggle("has-inquiry",!!n);if(!n)open(false);
  count.textContent=n===1?T.one:T.many.replace("{n}",n);
  list.replaceChildren.apply(list,on.map(item));
  var m=n===1?on[0].dataset.ask:[T.intro].concat(on.map(function(b){return"\u2022 "+b.dataset.lot}),["",T.askMany]).join("\n");
  wa.href="https://wa.me/"+T.wa+"?text="+encodeURIComponent(m||"");
  mail.href="mailto:"+T.mail+"?subject="+encodeURIComponent(T.subject)+"&body="+encodeURIComponent(m||"")}
btns.forEach(function(b){b.addEventListener("click",function(){set(b,!isOn(b))})});
toggle.addEventListener("click",function(){open(panel.hidden)});
d.addEventListener("keydown",function(e){if(e.key==="Escape"&&!panel.hidden){open(false);toggle.focus()}});
})();
