(function(){var d=document,B=d.body.dataset,el=function(i){return d.getElementById(i)};
/* language switcher: same behaviour as the Dr Carton homepage */
var bn=el("lang-btn"),mn=el("lang-menu"),it=[].slice.call(mn.querySelectorAll("a"));
function open(o){mn.hidden=!o;bn.setAttribute("aria-expanded",String(o))}
bn.addEventListener("click",function(){open(mn.hidden)});
bn.addEventListener("keydown",function(e){if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();open(true);(mn.querySelector("[aria-checked=true]")||it[0]).focus()}});
d.addEventListener("click",function(e){if(!mn.hidden&&!el("langs").contains(e.target))open(false)});
d.addEventListener("keydown",function(e){if(e.key==="Escape"&&!mn.hidden){open(false);bn.focus()}});
mn.addEventListener("keydown",function(e){var i=it.indexOf(d.activeElement),n=it.length;
if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();it[(i+(e.key==="ArrowDown"?1:-1)+n)%n].focus()}
else if(e.key==="Home"){e.preventDefault();it[0].focus()}else if(e.key==="End"){e.preventDefault();it[n-1].focus()}
else if(e.key==="Tab")open(false)});
/* inquiry cart */
var btns=[].slice.call(d.querySelectorAll(".btn-add")),bar=el("inquiry-bar");
function upd(){var on=btns.filter(function(b){return b.getAttribute("aria-pressed")==="true"});
bar.hidden=!on.length;d.body.classList.toggle("has-inquiry",!!on.length);
el("inquiry-count").textContent=B.selected.replace("{n}",on.length);
var t=B.intro+"\n"+on.map(function(b){return"\u2022 "+b.dataset.lot}).join("\n");
el("inquire-together").href="https://wa.me/"+B.wa+"?text="+encodeURIComponent(t);
el("inquire-together-email").href="mailto:"+B.mail+"?subject="+encodeURIComponent(B.subject)+"&body="+encodeURIComponent(t)}
btns.forEach(function(b){b.addEventListener("click",function(){var on=b.getAttribute("aria-pressed")!=="true";
b.setAttribute("aria-pressed",String(on));b.firstElementChild.textContent=on?B.added:B.add;upd()})});
})();
