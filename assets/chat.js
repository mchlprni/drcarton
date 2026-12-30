/* The chat in the hero: example conversations write themselves, like on WhatsApp, until the visitor writes.
   Sending opens the real chat with Dr Carton. Examples come from data/i18n/<lang>.json ("chat"), through chat_html() in _tools/home.py. */
(function(){
var d=document,box=d.getElementById("chat");if(!box)return;
var T=JSON.parse(box.dataset.chat),log=box.querySelector(".chat-log"),form=box.querySelector("form"),tx=box.querySelector("textarea"),
hint=tx.placeholder,live=true,seen=false,wake=null;
function bubble(t,me){var b=d.createElement("p");b.className="msg"+(me?" me":"");b.textContent=t;log.appendChild(b);return b}
function wait(ms){return new Promise(function(r){setTimeout(r,ms)}).then(function(){return seen||!live?0:new Promise(function(r){wake=r})})}
function stop(){if(!live)return;live=false;tx.placeholder=hint;if(wake)wake();var y=log.querySelector(".typing");if(y)y.remove()}
async function type(t){for(var i=1;i<=t.length&&live;i++){tx.placeholder=t.slice(0,i);await wait(i===1?300:34)}if(live){await wait(500);if(live)tx.placeholder=hint}}
async function play(){
  for(var k=0;live;k=(k+1)%T.demo.length){
    var s=T.demo[k];log.replaceChildren();
    await type(s[0]);if(!live)return;bubble(s[0],true);
    for(var i=1;i<s.length;i++){
      await wait(600);if(!live)return;
      var y=bubble("",false);y.classList.add("typing");y.innerHTML="<i></i><i></i><i></i>";
      await wait(1300);if(!live)return;y.remove();bubble(s[i],false)}
    await wait(4200)}
}
if(!matchMedia("(prefers-reduced-motion:reduce)").matches&&"IntersectionObserver" in window){
  new IntersectionObserver(function(e){seen=e[0].isIntersecting;if(seen&&wake){wake();wake=null}},{threshold:.3}).observe(box);
  play()}
tx.addEventListener("focus",stop);
tx.addEventListener("keydown",function(e){if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing&&matchMedia("(hover:hover)").matches){e.preventDefault();form.requestSubmit()}});
form.addEventListener("submit",function(e){
  e.preventDefault();stop();var v=tx.value.trim();
  if(v){log.replaceChildren();bubble(v,true);bubble(T.next,false);tx.value=""}
  window.open("https://wa.me/"+T.wa+"?text="+encodeURIComponent(T.greet+(v?"\n\n"+v:"")),"_blank","noopener")});
d.querySelectorAll("[data-start]").forEach(function(b){b.addEventListener("click",function(){
  stop();tx.value=b.getAttribute("data-start");tx.focus();tx.setSelectionRange(tx.value.length,tx.value.length)})});
})();
