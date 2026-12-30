/* Hero of the homepages: conversations with Dr Carton write themselves, one after the other, in a loop.
   The texts come from data/i18n/<lang>.json ("talk"), through talk_html() in _tools/home.py. The first one is in the HTML and stays if motion is reduced. */
(function(){
var log=document.getElementById("talk");
if(!log||matchMedia("(prefers-reduced-motion:reduce)").matches||!("IntersectionObserver" in window))return;
var talks=JSON.parse(log.dataset.talks),seen=false,wake=null;
new IntersectionObserver(function(e){seen=e[0].isIntersecting;if(seen&&wake){wake();wake=null}}).observe(log);
function wait(ms){return new Promise(function(r){setTimeout(r,ms)}).then(function(){return seen?0:new Promise(function(r){wake=r})})}
function add(cls,fill){
  var b=document.createElement("p"),old=[].slice.call(log.children);b.className=cls==="when"?cls:"msg "+cls;fill(b);
  var y=old.length?old[0].getBoundingClientRect().top:0;log.appendChild(b);log.scrollTop=log.scrollHeight;log.classList.toggle("full",log.scrollHeight>log.clientHeight+1);
  var d=old.length?y-old[0].getBoundingClientRect().top:0;
  if(d)old.forEach(function(o){o.animate([{transform:"translateY("+d+"px)"},{transform:"none"}],{duration:250,easing:"ease-out"})});
  b.animate([{opacity:0,transform:"translateY(16px) scale(.96)"},{opacity:1,transform:"none"}],{duration:250,easing:"ease-out"});return b}
function photo(src){return function(b){var i=new Image(320,240);i.alt="";i.src=src;b.appendChild(i)}}
async function say(m){
  if(m.when){await wait(700);add("when",function(b){b.textContent=m.t});return wait(1100)}
  if(m.i){var p=new Image();p.src=m.i;try{await p.decode()}catch(e){}}
  if(m.me){
    if(m.i){add("me pic",photo(m.i));return wait(700)}
    var on=document.createElement("span"),off=document.createElement("span");off.className="off";
    on.textContent="";off.textContent=m.t;add("me",function(b){b.append(on,off)});await wait(250);
    for(var i=1;i<=m.t.length;i++){on.textContent=m.t.slice(0,i);off.textContent=m.t.slice(i);await wait(30)}
    return wait(600)}
  var y=add("typing",function(b){b.innerHTML="<i></i><i></i><i></i>"});await wait(1100);y.remove();
  add("",function(b){b.textContent=m.t});await wait(700+m.t.length*24)}
(async function(){
  for(var k=0;;k=(k+1)%talks.length){
    log.replaceChildren();log.classList.remove("full");await wait(300);
    for(var i=0;i<talks[k].length;i++)await say(talks[k][i]);
    await wait(3000);
    await Promise.all([].map.call(log.children,function(b){return b.animate([{opacity:1},{opacity:0}],{duration:300,fill:"forwards"}).finished}))}
})();
})();
