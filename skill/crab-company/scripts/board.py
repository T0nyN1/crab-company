# -*- coding: utf-8 -*-
"""board.py: 把账本画成一页总看板。只读，不改任何数据。

风格：圆角卡片、渐变待办、走势图。左边是图标栏，按钮展开成带文字的，收起时指着图标会冒出名字；置顶的项目留在里面。项目页按情况分组，一个项目一张横版卡片，上面是封面。
每类一页，总览只放预览；只写用户用得上的：要做什么、哪里有问题、额度够不够。编号、内部状态、流水账不上页面。
深色下字一律纯白。页面里点选项、拖停线只是攒一段答复让用户复制，账本仍由合伙人用 co.py 写。
"""
import datetime as dt
import functools
import html
import json
import os
import re
from pathlib import Path
from urllib.parse import quote

import ai
import co
import rulebook
import looks
from lang import Words, _, langs
import lang

E = lambda x: html.escape(str(x if x is not None else ""))
up = lambda t: t[:1].upper() + t[1:]  # 英文句首大写，中文不受影响

DARK = """--win:#1c1b23;--main:#15141a;--card:#25242e;--ink:#fff;--sub:#fff;--line:#34333f;--chip:#32304a;--pill:#383744;--track:#3a3947;
--ind:#6d4bff;--indink:#c3b5ff;--rail:#0f1013;--nav:#3574f0;--lane:#1b1a22;--red:#f0364f;--l1:#ff4d63;--l2:#8f7bff;--sh:0 8px 24px rgba(0,0,0,.28)"""
CSS = """
:root{--win:#fff;--main:#f6f6f8;--card:#fff;--ink:#17161f;--sub:#6f6e7b;--line:#ececf1;--chip:#eaf0fe;--pill:#e6e7eb;--track:#dfe0e6;
--ind:#4a1fd6;--indink:#4a1fd6;--rail:#e6e8ef;--nav:#3368d6;--lane:#eceef3;--rc:72px;--rx:236px;--red:#e0122f;--l1:#e0122f;--l2:#4a3fa8;--sh:0 8px 24px rgba(40,40,90,.06)}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){@DARK@}}
:root[data-theme=dark]{@DARK@}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .stp.done{background:#14432f;color:#fff}}:root[data-theme=dark] .stp.done{background:#14432f;color:#fff}
*{box-sizing:border-box}[hidden]{display:none!important}
html,body{height:100%}
body{margin:0;color:var(--ink);font:14px/1.5 "Avenir Next","PingFang SC","Hiragino Sans GB",sans-serif;background:var(--main)}
a{color:inherit}button,input{font:inherit;color:inherit}button{border:0;background:none;cursor:pointer;padding:0}
:focus-visible{outline:2px solid var(--ind);outline-offset:2px}
.win{height:100%;display:grid;grid-template-columns:var(--rc) minmax(0,1fr);background:var(--win);overflow:hidden}
.native{--rc:80px}.wide{--rc:var(--rx)}
.rail{--in:calc((var(--rs) - 40px)/2);--rs:72px;position:relative;z-index:8;width:var(--rc);height:100%;min-height:0;display:flex;flex-direction:column;padding:20px 0 14px;background:var(--rail);overflow:hidden}
.native .rail{--rs:80px;padding-top:50px}
.rb,.ri{position:relative;display:flex;align-items:center;gap:12px;flex:none;width:auto;height:40px;margin:0 var(--in) 4px;padding:0 10px;border-radius:11px;text-decoration:none;font-weight:500;white-space:nowrap;text-align:left}
.rn,#pins{display:flex;flex-direction:column}.rb{padding:0 1px;gap:13px;margin-bottom:18px;font-size:16px;font-weight:700}.logo{width:38px;height:38px;flex:none;display:block}.logo svg{display:block;width:100%;height:100%}
.ri svg{width:20px;height:20px;flex:none;stroke-width:1.8}button.ri:hover,.ri.pin:hover{background:color-mix(in srgb,var(--ink) 8%,transparent)}.ri.ri[aria-current=true],.ri.pin.pin:has([aria-current=true]){background:var(--nav);color:#fff}
.tx{overflow:hidden;text-overflow:ellipsis;min-width:0;flex:1}:root:not(.wide) .rail .tx{visibility:hidden}:root:not(.wide) .un{display:none}
.nm{position:fixed;z-index:20;transform:translateY(-50%);padding:6px 11px;border-radius:9px;background:#17161f;color:#fff;font-size:13px;font-weight:500;white-space:nowrap;pointer-events:none;box-shadow:0 0 0 1px rgba(255,255,255,.12),0 8px 22px rgba(10,14,40,.24)}
.ri em{position:absolute;right:1px;top:1px;min-width:17px;height:17px;padding:0 4px;border-radius:9px;background:var(--red);color:#fff;font:600 10.5px/17px "Avenir Next",sans-serif;text-align:center}.wide .ri em{right:10px;top:11.5px}
.rp{flex:1;min-height:0;overflow:hidden auto;scrollbar-width:none;mask-image:linear-gradient(#000 calc(100% - 22px),transparent);margin-top:10px;padding-top:12px;position:relative}.rp::before{content:"";position:absolute;top:0;left:var(--in);right:var(--in);border-top:1px solid color-mix(in srgb,var(--ink) 14%,transparent)}
.rp .cap{display:block;margin:0 calc(var(--in) + 10px) 6px;font-size:12px;color:var(--sub);white-space:nowrap;height:18px}#pins:empty+.hint{display:block}.hint{display:none;margin:0 calc(var(--in) + 10px);font-size:12px;color:var(--sub);line-height:1.6;width:180px}
:root:not(.wide) body:not(.haspin) .rp::before{opacity:0}
.ri.pin{padding:0 6px}.ri.pin a{display:flex;align-items:center;gap:14px;flex:1;min-width:0;height:100%;text-decoration:none}.ri.pin a::after{content:"";position:absolute;inset:0;border-radius:11px}
.ch{position:relative;flex:none}.ch .ico{display:grid;width:28px;height:28px;font-size:12.5px}.ch .dot{position:absolute;right:-3px;top:-3px;width:10px;height:10px;border:2px solid var(--rail)}
.un{position:relative;z-index:1;flex:none;width:26px;height:26px;display:grid;place-items:center;border-radius:7px;opacity:0}.un svg{width:14px;height:14px}.ri.pin:hover .un,.un:focus-visible{opacity:1}.un:hover{background:color-mix(in srgb,currentColor 18%,transparent)}
.rq{margin:8px calc(var(--in) + 10px) 12px;white-space:nowrap;font-size:12px;height:28px;text-align:left}.rq i{display:block;position:relative;height:5px;margin-top:6px;border-radius:3px;background:color-mix(in srgb,var(--ink) 16%,transparent)}.rq i b{position:absolute;inset:0 auto 0 0;border-radius:3px;background:var(--nav)}.rq i u{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--red)}
:root:not(.wide) .rq{visibility:hidden}
body[data-at=p] .win{grid-template-columns:var(--rc) 304px minmax(0,1fr)}body:not([data-at=p]) .side{display:none}
.side{padding:28px 24px 22px;border-right:1px solid var(--line);overflow-y:auto;display:flex;flex-direction:column}
.eye{font-size:13px;color:var(--sub)}.eye:has(>:empty){display:none}h1,.side h2{font-size:20px;line-height:1.3;margin:0;font-weight:700;letter-spacing:-.01em}
.find{display:flex;align-items:center;gap:9px;border:1.5px solid var(--track);border-radius:11px;padding:0 13px;height:44px;background:var(--card);color:var(--sub);cursor:text}
.find:focus-within{border-color:var(--ind)}.find svg{width:17px;height:17px;flex:none}.find input{flex:1;min-width:0;border:0;background:none;outline:0;color:var(--ink)}
.seek{position:relative;z-index:3;display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:22px}.seek .find{flex:0 1 440px;min-width:0}
#picked{display:flex;flex-wrap:wrap;gap:8px}#picked button{border-radius:999px;background:var(--chip);padding:6px 12px;font-size:13px;font-weight:500}#picked button::after{content:"×";margin-left:7px;color:var(--indink);font-weight:700}
.pop{position:absolute;left:0;top:52px;width:min(560px,100%);background:var(--card);border-radius:18px;padding:18px 20px 20px;box-shadow:0 0 0 1px var(--line),0 18px 44px rgba(20,20,60,.2);animation:in .16s ease-out}.pop .pills+.lab{margin-top:18px}
.side hr{width:100%;border:0;border-top:1px solid var(--line);margin:20px 0}
.lab{font-weight:500;color:var(--sub);font-size:13px}.note{font-size:12px;color:var(--sub);margin-top:3px}
.ends{display:flex;justify-content:space-between;font-weight:700;margin:14px 0 2px}.ends small{font-weight:500;font-size:12px;color:var(--sub);margin-right:4px}
.sl{position:relative;height:26px}.sl i{position:absolute;top:12px;height:2px;border-radius:2px;background:var(--track);left:0;right:0}.sl i.f{background:var(--ind);right:auto}
.sl b{position:absolute;top:4px;width:18px;height:18px;margin-left:-9px;border-radius:50%;background:var(--ind)}
.sl u{position:absolute;top:7px;width:2px;height:12px;background:var(--ink)}
.sl input{position:absolute;inset:0;width:calc(100% + 18px);left:-9px;margin:0;height:26px;background:none;-webkit-appearance:none;appearance:none;cursor:pointer}
.sl input::-webkit-slider-runnable-track{background:none;height:26px}
.sl input::-webkit-slider-thumb{-webkit-appearance:none;width:18px;height:18px;margin-top:4px;border-radius:50%;background:var(--card);border:5px solid var(--ind)}
.sl input::-moz-range-thumb{width:8px;height:8px;border-radius:50%;background:var(--card);border:5px solid var(--ind)}
.row{display:flex;justify-content:space-between;gap:12px;padding:13px 0;border-bottom:1px solid var(--line)}.row b{font-weight:600;text-align:right}.row a{white-space:nowrap}.row span{color:var(--sub);font-size:13px;white-space:nowrap}
.pills{display:flex;flex-wrap:wrap;gap:8px;margin-top:11px}
.pills button{border-radius:999px;background:var(--pill);padding:7px 14px;font-size:13px;font-weight:500}.pills button[aria-pressed=true]{background:var(--ind);color:#fff}
.bag{margin-top:auto;border-radius:18px;padding:14px;display:flex;align-items:center;gap:12px;color:#fff;background:linear-gradient(105deg,#b03fd6,#2566e8);box-shadow:0 14px 28px rgba(60,80,230,.28)}
.bagw{position:fixed;z-index:6;right:32px;bottom:26px;width:min(400px,calc(100vw - 36px));animation:in .22s ease-out}.bagw.none{display:none}body:has(.bagw:not(.none)) .main{padding-bottom:124px}
td.d{width:1%}.set{display:grid;gap:18px;max-width:620px}.set .card{padding:22px 24px}.set h2{font-size:16px;margin:0 0 16px}.set .note{margin:10px 0 0}.set .note~.sw{margin:16px 22px 0 0}.set .more .sw{display:flex;width:fit-content;max-width:100%;margin:12px 0 0}.set .btns{margin-top:16px}
.bag b{display:block;line-height:1.35}.bag small{font-size:12px;display:block;line-height:1.4;overflow-wrap:anywhere}.bag div{flex:1;min-width:0}.bag button,.bag a{font-weight:700;color:#fff;text-decoration:none;white-space:nowrap;padding:6px 2px}
.tile{width:42px;height:42px;border-radius:12px;background:#fff;color:#4a1fd6;display:grid;place-items:center;flex:none}.tile svg{width:22px;height:22px}.ask .ico{width:44px;height:44px}.ask .ico:not(.im){box-shadow:0 0 0 2px #fff}
.main{background:var(--main);padding:28px max(32px,(100% - 1360px)/2) 32px;overflow-y:auto;min-width:0}
.head{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:26px}
.boss{position:relative;display:flex;align-items:center;gap:10px;background:var(--card);border-radius:14px;padding:6px 14px 6px 6px;text-decoration:none;font-weight:600;box-shadow:var(--sh);white-space:nowrap}
.boss i{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,#ff9a2e,#f0561f);display:grid;place-items:center;color:#fff}.boss i svg{width:19px;height:19px}
.boss.on::after{content:"";position:absolute;top:-3px;right:-3px;width:11px;height:11px;border-radius:50%;background:var(--red);border:2px solid var(--main)}
.view>h2,.hd h2{font-size:18px;margin:0;font-weight:700}.view h3{font-size:14px;margin:24px 0 11px;font-weight:700}
.hd{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:30px 0 14px}.hd button{color:var(--sub);font-weight:500;font-size:13px}.hd button:hover{color:var(--ink)}
.depts{display:flex;gap:11px;overflow-x:auto;padding:2px 2px 14px;margin:0 -2px -14px}
.depts button{flex:1 0 84px;background:var(--card);border-radius:18px;padding:16px 4px 14px;text-align:center;box-shadow:var(--sh);transition:transform .15s}
.depts button:hover{transform:translateY(-2px)}.depts b{display:block;margin-top:9px;font-weight:600;white-space:nowrap}.depts small{display:block;font-size:12px;color:var(--sub);white-space:nowrap}.depts strong{display:block;font-size:12.5px;margin-top:5px;font-weight:600}
.ico{width:38px;height:38px;border-radius:50%;display:inline-grid;place-items:center;color:#fff;background:var(--h);font-weight:700;flex:none;overflow:hidden}.ico svg{width:21px;height:21px}
.pi{border-radius:27%;letter-spacing:-.3px}.pi img{display:block;width:100%;height:100%;object-fit:cover}.pi.im{background:none}.pi.em{background:color-mix(in srgb,var(--h) 34%,#fff);font-size:1.5em}
.main{container-type:inline-size}
.feat{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
@container (max-width:760px){.feat{grid-template-columns:repeat(2,minmax(0,1fr))}.feat>:first-child:nth-last-child(odd){grid-column:1/-1}}
@container (max-width:470px){.feat{grid-template-columns:minmax(0,1fr)}}
.ask{border-radius:20px;padding:18px;color:#fff;display:flex;flex-direction:column;gap:13px;min-width:0}
.g0,.feat>.ask:nth-child(3n+1){background:linear-gradient(115deg,#2f6be4,#0878bd);box-shadow:0 14px 28px rgba(8,120,200,.28)}
.g1,.feat>.ask:nth-child(3n+2){background:linear-gradient(135deg,#b03fd6,#2566e8);box-shadow:0 14px 28px rgba(90,80,230,.28)}
.g2,.feat>.ask:nth-child(3n){background:linear-gradient(115deg,#d01c9c,#cf4a12);box-shadow:0 14px 28px rgba(220,60,90,.26)}
.ask .t{display:flex;gap:13px}.ask .t b{display:block;font-weight:600;line-height:1.42;overflow-wrap:anywhere}.ask .t small{font-size:12.5px;display:block;margin-top:3px}
.opts{display:flex;flex-wrap:wrap;gap:7px}
.shots{display:grid;gap:10px;align-content:start}.shots.n2{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.shots .w{grid-column:1/-1}.shots figure{margin:0;min-width:0;border-radius:14px;overflow:hidden;background:rgba(12,8,60,.34);display:flex;flex-direction:column}
.shots img,.shots video{display:block;width:100%;height:100%;object-fit:contain;background:rgba(8,6,34,.5)}.shots .zoom,.shots video{aspect-ratio:16/9;width:100%;padding:0;cursor:zoom-in}.shots audio{width:calc(100% - 20px);margin:12px 10px 4px;height:36px}
.shots figcaption{padding:8px 11px 9px;font-size:12px;display:flex;flex-wrap:wrap;gap:3px 10px;align-items:center;justify-content:space-between}.shots figcaption b{font-weight:600;overflow-wrap:anywhere}.shots figcaption span{display:flex;gap:10px;flex-wrap:wrap}.shots figcaption a,.shots figcaption button{color:#fff;font-size:12px;text-decoration:underline;text-underline-offset:2px;text-decoration-color:rgba(255,255,255,.5)}.shots figcaption a:hover,.shots figcaption button:hover{text-decoration-color:#fff}
.shots .opts{padding:9px 10px 10px;margin-top:auto}.shots .opts button{flex:1;text-align:center;padding:7px 4px;white-space:nowrap}.shots figure:has(.opts [aria-pressed=true]){box-shadow:0 0 0 3px #fff}
.sayb{display:flex;gap:8px;align-items:center}.sayb .why{flex:1;min-width:0}.askb{flex:none;border-radius:12px;padding:8px 13px;font-size:13px;font-weight:600;background:rgba(255,255,255,.92);color:#17161f}.askb:hover{background:#fff}.askb[hidden]{display:none}
.thr{display:grid;gap:7px;font-size:13px}.bub{max-width:92%;border-radius:14px 14px 14px 5px;background:rgba(12,8,60,.34);padding:8px 12px;overflow-wrap:anywhere;white-space:pre-line}.bub.me{justify-self:end;border-radius:14px 14px 5px 14px;background:rgba(255,255,255,.94);color:#17161f}.bub small{display:block;font-size:11px;margin-top:3px;opacity:.82}.bub.wt{animation:wt 1.6s ease-in-out infinite}.thr details summary{cursor:pointer;font-size:12px;list-style:none;text-decoration:underline;text-underline-offset:2px}.thr details[open]{display:grid;gap:7px}@keyframes wt{50%{opacity:.55}}
#add{display:none;align-items:center;gap:6px;flex:none;border-radius:999px;background:var(--ind);color:#fff;padding:8px 16px 8px 12px;font-size:14px;font-weight:600}#add:hover{filter:brightness(1.12)}#add svg{width:17px;height:17px}body[data-at=projects] #add{display:flex}
.addb{border:0;padding:0;margin:auto;width:min(540px,94vw);max-height:92vh;border-radius:22px;background:var(--card);color:var(--ink);box-shadow:0 24px 70px rgba(12,10,50,.35)}.addb[open]{animation:in .16s ease-out}.addb::backdrop{background:rgba(8,7,20,.5)}.addb form{padding:24px}.addb h2{margin:0;font-size:19px}.addb .pills{margin-top:14px}.addb .small{margin:12px 0;line-height:1.5}
.addb textarea{display:block;width:100%;min-height:132px;resize:vertical;border:0;border-radius:14px;padding:12px 14px;font:inherit;font-size:14px;line-height:1.55;background:var(--pill);color:var(--ink);user-select:text}.addb textarea::placeholder{color:var(--sub);opacity:1}.addb .btns{justify-content:flex-end;margin-top:16px}.addb .btns button{padding:9px 18px;font-size:14px}.addb .btns .pri{background:var(--ind);color:#fff;font-weight:600}.addb .btns .pri:disabled{opacity:.45}.addb .err{margin:0;color:var(--red);font-size:13px}
.addb label{display:block;margin:14px 0 6px;font-size:13px;font-weight:600}.addb input,.addb select{display:block;width:100%;border:0;border-radius:12px;padding:10px 14px;font:inherit;font-size:14px;background:var(--pill);color:var(--ink);user-select:text}.addb input::placeholder{color:var(--sub);opacity:1}#rut{min-height:76px}
.hd.first{margin-top:0}.hd h3{margin:0}.hd h3 i{font-style:normal;font-weight:500;margin-left:8px;color:var(--sub)}.rls{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(320px,100%),1fr));gap:18px;align-items:start}.more>.rls{margin-top:14px}.nr{padding:6px 18px}.nr button{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:2px 16px;width:100%;padding:10px 0;text-align:left;border-top:1px solid var(--line)}.nr button:first-child{border:0}.nr b{font-weight:600;overflow-wrap:anywhere}
.rl{display:flex;flex-direction:column;gap:10px;padding:16px 18px}.rl.new{box-shadow:var(--sh),inset 0 0 0 1.5px var(--ind)}.rl.off{background:none;box-shadow:inset 0 0 0 1.5px var(--line)}.kds{display:flex;flex-wrap:wrap;gap:6px}.kd{border-radius:999px;background:var(--chip);padding:3px 10px;font-size:12px;font-weight:500}
.mm{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(250px,100%),1fr));gap:14px}.mm button{display:flex;flex-direction:column;gap:9px;text-align:left;border-radius:18px;padding:15px 18px 17px;background:var(--card);box-shadow:var(--sh)}.mm button[aria-pressed=true]{box-shadow:var(--sh),inset 0 0 0 2px var(--ind)}.mm b{display:flex;justify-content:space-between;gap:12px;width:100%;font-size:15px;font-weight:600}.mm em{font-style:normal;font-weight:500;color:var(--sub)}
.mk{display:flex;justify-content:space-between;align-items:center;gap:14px;width:100%;font-size:13px}.mk>span:first-child{min-width:0;overflow-wrap:anywhere}.ds{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:5px;flex:none;max-width:60%}.ds i,.lg i{width:11px;height:11px;border-radius:50%;flex:none;box-shadow:inset 0 0 0 1.5px var(--ind)}.ds .on,.lg .on{background:var(--ind)}.ds .try,.lg .try{background:linear-gradient(90deg,var(--ind) 50%,transparent 50%)}.lg{display:flex;flex-wrap:wrap;gap:6px 18px;margin:-4px 0 14px;font-size:12px;color:var(--sub)}.lg span{display:flex;align-items:center;gap:6px}.rh{margin:34px 0 0}.rh+.hd{margin-top:14px}.rh+.card{margin-top:14px}
.rt{margin:0;font-size:15px;font-weight:600;line-height:1.5;overflow-wrap:anywhere}.eg{display:flex;gap:10px;font-size:13px;line-height:1.5}.eg b{flex:none;font-weight:600}.eg.no b{color:var(--red)}.eg.ok b{color:var(--indink)}.eg span{min-width:0;overflow-wrap:anywhere}.rl .more>summary{margin:0;font-weight:500;color:var(--sub);font-size:12px}
.q{margin-top:10px;padding-left:12px;border-left:2px solid var(--line);font-size:13px;line-height:1.5;overflow-wrap:anywhere;user-select:text}.q small{display:block;color:var(--sub);font-size:12px}.rl .shots figure{background:var(--pill)}.rl .shots img{background:none}.rl .shots figcaption a,.rl .shots figcaption button{color:var(--ink)}
.li.new b{overflow-wrap:anywhere}.li.new+.cols{margin-top:26px}
#cols{display:none;background:var(--chip);border-radius:999px;padding:3px;gap:2px;flex:none}body[data-at=asks] #cols{display:flex}#cols button{width:36px;height:28px;border-radius:999px;display:grid;place-items:center;color:var(--sub)}#cols svg{width:17px;height:17px}#cols [aria-pressed=true]{background:var(--card);color:var(--ink);box-shadow:0 1px 4px rgba(20,20,60,.16)}
.set details[open]{display:grid;gap:10px;justify-items:start}
.feat.pk{grid-auto-rows:2px;row-gap:0;align-items:start}
.one #v-asks .feat{grid-template-columns:minmax(0,1fr);max-width:1080px}.one #v-asks .feat>*{grid-column:auto}
@container (min-width:640px){.one #v-asks .ask.md{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);grid-template-rows:repeat(6,auto) 1fr;column-gap:20px}.one #v-asks .ask.md>*{grid-column:2}.one #v-asks .ask.md>.shots{grid-column:1;grid-row:1/-1}.one #v-asks .ask.md>.f{align-self:end;grid-row:-2}}
dialog.big{border:0;padding:0;margin:auto;max-width:94vw;max-height:94vh;background:none;color:#fff;overflow:visible;text-align:center}dialog.big::backdrop{background:rgba(8,7,20,.86)}dialog.big img{display:block;min-width:min(78vw,960px);max-width:94vw;max-height:84vh;object-fit:contain;border-radius:12px;margin:auto;background:#14121f}dialog.big p{margin:12px 0 0;font-weight:600}dialog.big nav{display:flex;gap:10px;justify-content:center;margin-top:10px}dialog.big button{border-radius:999px;background:rgba(255,255,255,.16);color:#fff;padding:7px 16px;font-size:13px;font-weight:600}dialog.big button:hover{background:rgba(255,255,255,.28)}
.feat>.wide{grid-column:1/-1}.news{display:grid;gap:8px}.nw{display:flex;align-items:center;gap:10px 12px;flex-wrap:wrap;border-radius:14px;background:rgba(12,8,60,.24);padding:10px 12px}.nw .m{flex:1 1 180px;min-width:0}.nw b{display:block;font-weight:600;overflow-wrap:anywhere}.nw small{display:block;font-size:12px;overflow-wrap:anywhere}.nw .ico{width:34px;height:34px}
.nw a,.nw button{flex:none;border-radius:999px;padding:6px 14px;font-size:12.5px;font-weight:600;text-decoration:none;color:#fff;background:rgba(12,8,60,.34)}.nw a{background:#fff;color:#17161f}.nw a:hover{background:#ececf6}.nw button:hover{background:rgba(12,8,60,.55)}
.why{width:100%;border:0;border-radius:12px;padding:9px 12px;font:inherit;font-size:13px;background:rgba(12,8,60,.34);color:#fff;user-select:text}.why::placeholder{color:#fff;opacity:1}.btns+.why{background:var(--pill);color:var(--ink)}.btns+.why::placeholder{color:var(--ink)}.btns+.why{margin-top:10px}
.opts button{border-radius:14px;background:rgba(12,8,60,.24);color:#fff;padding:5px 12px;font-size:12.5px;font-weight:500;text-align:left;line-height:1.45}
.opts button:hover{background:rgba(12,8,60,.42)}.opts button.best{box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.85)}.opts button[aria-pressed=true]{background:#fff;color:#17161f;font-weight:600}.opts button[aria-pressed=true]::before{content:"✓ "}
.ask .f{margin-top:auto;display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:12.5px;font-weight:500}.ask .f span{overflow-wrap:anywhere;min-width:0}
.ask .f a{flex:none;border-radius:999px;background:#fff;color:#17161f;padding:7px 15px;font-size:13px;font-weight:600;text-decoration:none}.ask .f a:hover{background:#ececf6}
.half{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px}
@container (max-width:680px){.half{grid-template-columns:minmax(0,1fr);gap:0}}
.hot{display:grid;gap:12px}.hot>div,.li{background:var(--card);border-radius:16px;padding:12px 15px;display:flex;align-items:center;gap:13px;box-shadow:var(--sh);min-width:0}
.hot .m{flex:1;min-width:0}.hot b{font-weight:600;display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.hot small{font-size:12px;color:var(--sub);display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hot .r{text-align:right;flex:none}
.chart{position:relative;height:190px}.chart.big{height:300px}.chart svg{display:block;width:100%;height:100%;overflow:visible}.chart text{fill:var(--sub);font-size:11px}.chart text.cap{fill:var(--l2);font-weight:600}
.tip{position:absolute;pointer-events:none;background:var(--card);border-radius:10px;padding:5px 11px;font-size:12px;box-shadow:0 8px 24px rgba(20,20,60,.18);white-space:nowrap;transform:translate(-50%,-100%)}.tip b{display:block}
.say{font-weight:600;margin:0 0 8px}
.sw{display:inline-flex;align-items:center;gap:8px;font-size:12.5px;font-weight:500}.sw i{width:34px;height:20px;border-radius:20px;background:var(--track);position:relative;transition:background .15s}.sw i::after{content:"";position:absolute;top:3px;left:3px;width:14px;height:14px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.3);transition:left .15s}
.sw[aria-checked=true] i{background:var(--ind)}.sw[aria-checked=true] i::after{left:17px}
.lead{margin:0 0 18px;max-width:64ch;color:var(--sub)}.sks{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(320px,100%),1fr));gap:18px;align-items:start}.sk{padding:18px 20px}.sk .hd{margin:0 0 6px}.sk.no{background:none;box-shadow:inset 0 0 0 1.5px var(--line)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 8px}.chip{border-radius:999px;background:var(--chip);padding:6px 13px;font-size:13px;font-weight:500}.chip:hover{background:var(--track)}.chip[aria-pressed=true]{background:var(--ind);color:#fff}
.more>summary{cursor:pointer;width:max-content;margin-top:10px;font-size:13px;font-weight:500}.more .btns{margin-top:10px}details.li{display:block}details.li>summary{cursor:pointer;display:flex;gap:14px;align-items:baseline;list-style:none}details.li>summary b{flex:none}details.li>summary .clip{flex:1;min-width:0}details.li .btns{margin-top:12px}
.btns{display:flex;flex-wrap:wrap;gap:8px}.btns a,.btns button,.btn{border-radius:999px;background:var(--chip);padding:6px 13px;font-size:13px;font-weight:500;text-decoration:none}.btns a:hover,.btn:hover{background:var(--track)}.btns [aria-pressed=true]{background:var(--ind);color:#fff}
.li{margin-bottom:12px;flex-wrap:wrap}.li .m{flex:1 1 200px;min-width:0}.li b{font-weight:600}
.card{background:var(--card);border-radius:18px;padding:14px 18px;box-shadow:var(--sh);min-width:0}
.p{display:flex;flex-direction:column;padding:0;overflow:hidden}.in{flex:1;display:flex;flex-direction:column;gap:8px;padding:12px 14px 13px}.p .h{display:flex;gap:11px;align-items:center}.p .h>div{flex:1;min-width:0}.p .h b{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.small{font-size:12px;color:var(--sub)}
.cols{display:grid;gap:28px}.dp{min-width:0}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(236px,100%),1fr));gap:18px}
.view .dp h3{display:flex;align-items:center;gap:8px;margin:0 0 13px;font-size:15px}.dp h3 span{font-weight:500;color:var(--sub)}.p .st .clip{-webkit-line-clamp:1}.p .next{-webkit-line-clamp:1;font-size:13px}
.arc .li{margin:0}.arc .hd a{font-size:13px}.fold{display:flex;align-items:center;width:100%;text-align:left;border-radius:14px;background:var(--lane);padding:13px 16px}.view .fold h3{flex:1;margin:0}.fold::after{content:"";width:8px;height:8px;margin:0 4px 3px;border:solid var(--sub);border-width:0 2px 2px 0;transform:rotate(45deg);transition:transform .2s}.fold[aria-expanded=true]::after{transform:rotate(-135deg);margin-bottom:-3px}.fold:hover{background:var(--track)}.dp.shut .grid{display:none}.fold+.grid{margin-top:16px}
#v-projects .seek{position:sticky;top:-28px;z-index:4;margin:-16px 0 12px;padding:16px 0 12px;background:var(--main)}#v-projects .pop{top:68px}
/* 封面：自己的图；没有图，用放大虚化的图标，再没有就是一块颜色和一个字 */
.cv{position:relative;flex:none;aspect-ratio:16/9;overflow:hidden;display:grid;place-items:center;color:#fff}.cv>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 22%}.cv>img.bl{filter:blur(22px) saturate(1.25) brightness(.8);transform:scale(1.7)}
.cv .ico{position:relative;width:64px;height:64px;box-shadow:0 8px 22px rgba(10,10,40,.34)}.cv>i{font:700 64px/1 "Avenir Next","PingFang SC",sans-serif;letter-spacing:-.03em;opacity:.3}.cv>i.em{opacity:1;filter:drop-shadow(0 6px 12px rgba(10,10,40,.3))}
.side .cv{border-radius:16px;margin-bottom:14px}.ttl{display:flex;align-items:center;gap:14px;min-width:0}#tic:empty{display:none}#tic .ico{width:46px;height:46px;font-size:18px;display:grid}
.nb{position:absolute;z-index:1;right:9px;top:9px;min-width:30px;height:30px;padding:0 9px;border-radius:15px;background:var(--red);color:#fff;font:600 14px/30px "Avenir Next",sans-serif;text-align:center;text-decoration:none;box-shadow:0 3px 10px rgba(10,10,40,.3)}.nb:hover{filter:brightness(1.12)}.nb~.pinb{right:47px}
.pinb{position:absolute;z-index:1;right:9px;top:9px;width:30px;height:30px;border-radius:9px;display:grid;place-items:center;color:#fff;background:rgba(14,13,26,.62);opacity:0;transition:opacity .12s}.pinb svg,#pinit svg{width:15px;height:15px}.pinb:hover{background:#0e0d1a}.p:hover .pinb,.pinb:focus-visible,.pinb[aria-pressed=true]{opacity:1}.pinb[aria-pressed=true]{background:var(--nav)}.pinb[aria-pressed=true] svg path,#pinit[aria-pressed=true] svg path{fill:currentColor}@media(hover:none){.pinb{opacity:1}}
#pinit{display:flex;align-items:center;gap:7px}#pinit[aria-pressed=true]{background:var(--nav);color:#fff}
.st{display:flex;align-items:center;gap:6px;font-size:12px}.p .foot{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:auto;padding-top:4px}
.p details{font-size:12px}.p summary,.off summary{cursor:pointer;color:var(--sub);font-size:12px}.p details p{margin:6px 0 0;overflow-wrap:anywhere}
.dot{width:7px;height:7px;border-radius:50%;background:#9b9aa6;flex:none;display:inline-block}.dot.blue{background:#2f6be4}.dot.amber{background:#e8890c}.dot.green{background:#12a66a}.dot.red{background:var(--red)}
.clip{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}
.bar{height:5px;border-radius:3px;background:var(--track);overflow:hidden}.bar i{display:block;height:100%;border-radius:3px;background:linear-gradient(90deg,#2f6be4,#6a3df0)}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:16px;align-items:start}
table{border-collapse:collapse;width:100%}td{padding:8px 10px 8px 0;vertical-align:top;border-top:1px solid var(--line);font-size:13px;overflow-wrap:anywhere}tr:first-child td{border-top:0}td.d{white-space:nowrap;color:var(--sub);font-size:12px}
.menu{display:grid;gap:4px;margin:10px 0 4px}.menu a{display:flex;justify-content:space-between;padding:10px 14px;border-radius:12px;text-decoration:none;font-weight:500}.menu a:hover{background:var(--chip)}.menu a[aria-current=true]{background:var(--nav);color:#fff}
.back{font-size:13px;color:var(--sub);text-decoration:none;margin-bottom:12px;display:inline-block}.back:hover{color:var(--ink)}
.p{position:relative;transition:transform .15s,box-shadow .15s}.p:hover{transform:translateY(-2px);box-shadow:0 14px 30px rgba(40,40,90,.13)}
.p .h a,.hot b a,.li b a{text-decoration:none}.p .h a::after{content:"";position:absolute;inset:0;border-radius:18px}.p .foot>*{position:relative;z-index:1}
.view.on{animation:in .22s ease-out}@keyframes in{from{opacity:0;transform:translateY(6px)}}
/* 人事树 */
.tr{position:relative;overflow:hidden;border-radius:20px;background:var(--card);box-shadow:var(--sh);touch-action:none;cursor:grab;height:max(440px,calc(100dvh - 190px));user-select:none;-webkit-user-select:none}
.tr.in{height:max(400px,calc(100dvh - 240px))}.tr:active{cursor:grabbing}
.wd{position:absolute;left:0;top:0;transform-origin:0 0;will-change:transform}.wd svg.ln{position:absolute;left:0;top:0;width:1px;height:1px;overflow:visible}.wd path{fill:none;stroke:var(--track);stroke-width:2}.wd path.hot{stroke:var(--ind)}
.nd{position:absolute;left:0;top:0;width:206px;height:52px;display:flex;align-items:center;gap:10px;padding:0 12px 0 8px;border-radius:16px;background:var(--main);text-align:left;box-shadow:0 0 0 1px var(--line);transition:box-shadow .25s,background .25s}
.nd:hover{box-shadow:0 0 0 2px var(--track)}.nd .ico{width:34px;height:34px}.nd .ico svg{width:19px;height:19px}.nd>span:nth-child(2){flex:1;min-width:0}.nd b,.nd small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;line-height:1.35}.nd b{font-weight:600;font-size:13.5px}.nd small{font-size:11.5px;color:var(--sub)}
.nd em{font:600 11.5px/20px "Avenir Next",sans-serif;min-width:20px;padding:0 6px;border-radius:10px;background:var(--chip);color:var(--indink);text-align:center;transition:background .25s}.nd[aria-expanded=true] em{background:var(--ind);color:#fff}
.nd.sel{background:var(--card);box-shadow:0 0 0 2px var(--ind),0 12px 30px color-mix(in srgb,var(--ind) 30%,transparent)}
.tb{position:absolute;right:14px;top:14px;display:flex;gap:8px}.tb button{border-radius:999px;background:var(--pill);padding:5px 13px;font-size:12.5px;font-weight:500}
.wh{position:absolute;left:14px;right:14px;bottom:14px;display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;background:var(--card);border-radius:16px;padding:12px 16px;box-shadow:0 0 0 1px var(--line),0 -6px 34px rgba(20,20,60,.22);cursor:default}.wh>div:first-child{flex:1 1 200px;min-width:0}.wh b{font-weight:600}
/* 进度流程 */
.vs{position:relative;display:flex;align-items:center;gap:9px}.vs>button{display:inline-flex;align-items:center;gap:6px;border-radius:999px;background:var(--ind);color:#fff;font-weight:600;font-size:14px;padding:5px 13px}.vs>button:hover{color:#fff;filter:brightness(1.1)}.vs>button:disabled{filter:none;cursor:default}.vs svg{width:12px;height:12px}.vl{position:absolute;z-index:5;left:0;top:calc(100% + 8px);width:min(340px,80vw);max-height:340px;overflow:auto;background:var(--card);border-radius:16px;box-shadow:0 14px 44px rgba(20,20,60,.26);padding:6px;display:grid;gap:2px}.vl[hidden]{display:none}.vl button{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 10px;text-align:left;border-radius:11px;padding:9px 12px;color:var(--ink)!important;font-size:13px}.vl button:hover{background:var(--chip)}.vl [aria-pressed=true]{background:var(--chip)}.vl b{font-weight:600;grid-row:1/3;min-width:44px}.vl span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.vl small{color:var(--sub);font-size:12px}
.fl{display:flex;align-items:stretch;overflow-x:auto;padding:4px 4px 16px;margin:0 -4px}
.ph{flex:none;background:var(--card);border-radius:18px;box-shadow:var(--sh);padding:13px 16px 16px;min-width:138px;display:flex;flex-direction:column}.ph.cur{box-shadow:0 0 0 2px var(--ind),0 12px 28px color-mix(in srgb,var(--ind) 20%,transparent)}
.ph>button{display:flex;align-items:center;gap:7px;font-weight:600;white-space:nowrap;text-align:left;max-width:420px;align-self:flex-start;position:sticky;left:16px}.ph>button span{color:var(--sub);font-weight:500;font-size:12.5px}.ph>button::before{content:"";border:5px solid transparent;border-left-color:currentColor;border-right:0;transition:transform .2s}.ph>button[aria-expanded=true]::before{transform:rotate(90deg)}
.ph>button b{font-weight:600;overflow:hidden;text-overflow:ellipsis}.ph .bar{margin:9px 0 14px;flex:none}.ph .bar i{background:#12a66a}
.sq{display:flex;flex-wrap:wrap;gap:5px;margin:auto 0;max-width:150px}.sq i{width:11px;height:11px;border-radius:3px;background:var(--track)}.sq i.done{background:#12a66a}.sq i.skip{background:none;box-shadow:inset 0 0 0 1.5px var(--track)}.sq i.doing{background:#2f6be4}.sq i.wait{background:#b45a06}.sq i.block{background:#d3152c}
.sts{display:flex;align-items:center;margin:auto 0}.ar{flex:none;width:22px;height:2px;background:var(--track);position:relative;align-self:center}.ar::after{content:"";position:absolute;right:0;top:-4px;border:5px solid transparent;border-left-color:var(--track);border-right:0}
.stp{position:relative;flex:none;width:122px;min-height:54px;border-radius:14px;padding:8px 11px;text-align:left;background:var(--pill);line-height:1.35;animation:in .25s ease-out backwards}.stp b{display:block;font-size:13px;font-weight:600}.stp small{font-size:11.5px}
.stp.done{background:#e3f5ec;color:#0b5c3b}.stp.doing{background:#2f6be4;color:#fff}.stp.wait{background:#b45a06;color:#fff}.stp.block{background:#d3152c;color:#fff}.stp.skip{background:none;box-shadow:inset 0 0 0 1.5px var(--track)}
.stp.nx::before{content:"«下一步»";position:absolute;top:-10px;left:10px;background:var(--ind);color:#fff;font-size:10.5px;font-weight:600;border-radius:9px;padding:1px 8px}.stp.nx{outline:2px solid var(--ind);outline-offset:2px}.stp[aria-pressed=true]{outline:2px solid var(--ink);outline-offset:2px}
.par{display:grid;gap:14px;border:solid var(--sub);border-width:0 3px;border-radius:4px;padding:10px 0}.par>div{display:flex;align-items:center}.par>div::after{content:"";flex:1;min-width:14px;height:2px;background:var(--track)}
.strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(98px,1fr));gap:12px}.strip a{background:var(--card);border-radius:16px;padding:12px 14px;text-decoration:none;box-shadow:var(--sh)}.strip a.cur{box-shadow:0 0 0 2px var(--ind)}.strip b{display:block;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.strip .bar{margin-top:8px}
.hero{border-radius:22px;padding:20px 22px}.hero .bar{background:rgba(255,255,255,.28)}.hero .bar i{background:#fff}.hero h2{font-size:18px;margin:0;line-height:1.4}
.calm *{animation:none!important;transition:none!important}
.js .view:not(.on){display:none}
@media(max-width:900px){html,body{height:auto}.win{display:block;height:auto;padding-bottom:66px;overflow:visible}
.rail,.native .rail{position:fixed;z-index:5;inset:auto 0 0;width:auto;height:auto;overflow:visible;flex-direction:row;justify-content:space-around;padding:8px 6px calc(8px + env(safe-area-inset-bottom));background:var(--win);box-shadow:0 -6px 24px rgba(20,20,60,.12)}
.rn{display:contents}.ri,.wide .ri{margin:0;width:40px}.ri em,.wide .ri em{right:1px;top:1px}.rb,.rp,.rq,.ri.fix,.rail .tx{display:none}
.side{border:0;padding:22px 18px;overflow:visible}.main{padding:24px 18px;overflow:visible}#side{padding-bottom:8px}}
@media(max-width:900px){.tr,.tr.in{height:70dvh}.menu{display:flex;overflow-x:auto;scrollbar-width:none;margin:0}.menu a{white-space:nowrap;gap:6px;padding:8px 13px}
.win{background:var(--main)}.pinb,#pinit{display:none}.side .menu~:not(.btns){display:none}.bagw{left:18px;right:18px;bottom:calc(74px + env(safe-area-inset-bottom));width:auto}}
@container (max-width:470px){.grid{gap:12px}.grid .p{flex-direction:row}.grid .cv{width:104px;aspect-ratio:auto}.grid .cv .ico{width:46px;height:46px}.grid .cv>i{font-size:40px}.in{min-width:0}#v-projects .seek{top:0}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
""".replace("@DARK@", DARK)

# 顶着公文包的像素小螃蟹。mac/icon.swift 里有同一张，改了要一起改
CRAB = """
......bbbbb......
.RR...b...b...RR.
RR..RBBBBBBBR..RR
RR.RRBBBBBBBRR.RR
RRRRRbGbbbGbRRRRR
.RRR.BBBBBBB.RRR.
..R.RRRRRRRRR.R..
..RRRRRRRRRRRRR..
...RRRERRRERRR...
.RRRRRERRRERRRRR.
R..RRRRRRRRRRR..R
.RRRRRRRRRRRRRRR.
R...RRRRRRRRR...R
..RR.........RR..
""".split()
INK = {"R": "#ff6a52", "E": "#1c1430", "B": "#a4622c", "b": "#5f3214", "G": "#ffd873"}
LOGO = ('<svg viewBox="0 0 19 19" aria-hidden="true"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#7b3fe0"/><stop offset="1" stop-color="#2666e8"/></linearGradient></defs>'
        '<rect width="19" height="19" rx="4.4" fill="url(#lg)"/><g transform="translate(1 2.5)" shape-rendering="crispEdges">'
        + "".join(f'<path fill="{c}" d="{"".join(f"M{m.start()} {y}h{len(m[0])}v1h-{len(m[0])}z" for y, r in enumerate(CRAB) for m in re.finditer(k + "+", r))}"/>' for k, c in INK.items()) + "</g></svg>")

I = {k: f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{v}</svg>' for k, v in {
    "home": '<path d="M4 10.5 12 4l8 6.5V19a1 1 0 0 1-1 1h-4.5v-6h-5v6H5a1 1 0 0 1-1-1z"/>',
    "asks": '<path d="M4 13.5 6.5 5h11L20 13.500V19H4zM4 13.500h4.500l1.200 2.500h4.600l1.200-2.500H20"/>',
    "projects": '<path d="M3.500 6.500a1 1 0 0 1 1-1h4.800l2 2.500h8.200a1 1 0 0 1 1 1v9.500a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1z"/>',
    "tasks": '<path d="M10 6h11M10 12h11M10 18h11"/><path d="m3 6 1.5 1.5L7 5M3 12l1.5 1.5L7 11M3 18l1.5 1.5L7 17"/>',
    "people": '<circle cx="9" cy="8" r="3.300"/><path d="M3 19.500c0-7 12-7 12 0M15.500 5a3.200 3.200 0 0 1 0 6.100M18 14.300c2 .9 3 2.700 3 5.200"/>',
    "rules": '<path d="M5 5a2 2 0 0 1 2-2h12v18H7a2 2 0 0 1-2-2z"/><path d="M5 18.500A2 2 0 0 1 7 17h12M9.500 7.500h5.500M9.500 11h5.500"/>',
    "skills": '<path d="M10 4.500a2 2 0 0 1 4 0V6h4a1 1 0 0 1 1 1v3.500h-1.500a2 2 0 0 0 0 4H19V19a1 1 0 0 1-1 1h-3.500v-1.500a2 2 0 0 0-4 0V20H6a1 1 0 0 1-1-1v-4H3.800a2 2 0 0 1 0-4H5V7a1 1 0 0 1 1-1h4z"/>',
    "usage": '<path d="M4 20h16M6.500 16v-4M12 16V5M17.500 16V9"/>',
    "log": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.500 2"/>',
    "set": '<path fill="currentColor" fill-rule="evenodd" stroke-width="1.4" d="M10.31 5.21L10.58 2.51L13.42 2.51L13.69 5.21L15.61 6.00L17.71 4.28L19.72 6.29L18.00 8.39L18.79 10.31L21.49 10.58L21.49 13.42L18.79 13.69L18.00 15.61L19.72 17.71L17.71 19.72L15.61 18.00L13.69 18.79L13.42 21.49L10.58 21.49L10.31 18.79L8.39 18.00L6.29 19.72L4.28 17.71L6.00 15.61L5.21 13.69L2.51 13.42L2.51 10.58L5.21 10.31L6.00 8.39L4.28 6.29L6.29 4.28L8.39 6.00ZM15.2 12a3.2 3.2 0 1 0-6.4 0 3.2 3.2 0 0 0 6.4 0z"/>',
    "pin": '<path d="M9 4h6M10 4v6l-3 3.500V15h10v-1.500L14 10V4M12 15v5.500"/>',
    "un": '<path d="M6 6l12 12M18 6 6 18"/>',
    "fix": '<rect x="3.500" y="5" width="17" height="14" rx="2.500"/><path d="M9.500 5v14"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "find": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    "user": '<circle cx="12" cy="8" r="4" fill="currentColor"/><path fill="currentColor" d="M4 21c0-9 16-9 16 0z"/>',
    "choice": '<path d="M9 6h12M9 12h12M9 18h12"/><circle cx="4" cy="6" r="1.300" fill="currentColor"/><circle cx="4" cy="12" r="1.300" fill="currentColor"/><circle cx="4" cy="18" r="1.300" fill="currentColor"/>',
    "c3": '<path d="M4 5h4v14H4zM10 5h4v14h-4zM16 5h4v14h-4z"/>', "c1": '<path d="M4 5h16v6H4zM4 13h16v6H4z"/>',
    "look": '<path d="M2 12c5-8.500 15-8.500 20 0-5 8.500-15 8.500-20 0z"/><circle cx="12" cy="12" r="3" fill="currentColor"/>',
    "confirm": '<circle cx="12" cy="12" r="9"/><path d="m8 12.500 2.800 2.800L16.500 9"/>',
    "self": '<circle cx="8" cy="15" r="4.500"/><path d="m11.500 11.500 8-8M16 7l3 3"/>',
    "send": '<path fill="currentColor" d="M3 11 21 3l-7 18-3-7z"/>',
    "game": '<rect x="2" y="7" width="20" height="11" rx="5.500"/><path d="M7 10.500v4M5 12.500h4"/><path d="M15.500 11.500h.01M18 14h.01" stroke-width="2.800"/>',
    "research": '<path d="M17 5H7l6 7-6 7h10"/>',
    "software": '<path d="m8 7-5 5 5 5M16 7l5 5-5 5"/>',
    "media": '<path fill="currentColor" d="M8 5v14l11-7z"/>',
    "life": '<circle cx="12" cy="8" r="3.500" fill="currentColor"/><path fill="currentColor" d="M5 20c0-8 14-8 14 0z"/>',
    "tools": '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7.500" stroke-width="3.500" stroke-dasharray="3.200 2.690" stroke-linecap="butt"/>',
}.items()}
HUE = {"game": "#d63377", "research": "#2f5fb0", "software": "#0e8a5f", "media": "#d3152c", "life": "#cf4a12", "tools": "#5a35d6"}
MORE = ("#0f7c8a", "#8a3ffc", "#b0530a", "#3f7d20", "#9b2c5e", "#44546a")  # 别的部门按顺序拿
VIEWS = Words({"home": "总览", "asks": "待办", "projects": "项目", "people": "人事", "rules": "记忆", "skills": "插件", "usage": "用量", "log": "记录", "set": "设置"})
# 项目按「要不要你管」分组，不按内部状态
GROUPS = Words({"you": ("等你", "amber"), "bad": ("有严重问题", "red"), "go": ("在推进", "blue"), "stale": ("停着没动", ""), "plan": ("还没开工", ""), "live": ("上线了，没事", "green"), "off": ("做完和暂停", "")})
WEEK = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")


def link(x, text=None):
    """路径、网址变成能点的链接；不是链接的返回空。"""
    x, text = str(x or ""), text or _("看来源")
    if re.match(r"^(https?|claude|codex)://", x):
        return f'<a href="{E(x)}">{text}</a>'
    p = Path(x).expanduser()
    if x.startswith(("/", "~")) and not co.fenced(p) and p.exists():
        return f'<a href="file://{quote(str(p))}">{text}</a>'
    return ""


SHOW = re.compile(r"\.(png|jpe?g|gif|webp|svg|mp4|mov|mp3|wav|m4a|pdf|html?)$|^https?://", re.I)


def find_link(x, text=None):
    """来源里写了好几处的，先挑能直接看的（图、视频、网页、文件夹），没有就挑第一个打得开的。"""
    ok = [y for y in (z.strip() for z in re.split(r"[；;、，,\n]", str(x or ""))) if link(y)]
    return link(x, text) or link(next((y for y in ok if SHOW.search(y) or Path(y).expanduser().is_dir()), ok[0] if ok else ""), text)


chat_url = co.chat_url


def ico(dept, name=""):
    return f'<span class="ico" style="--h:{HUE.get(dept, "#5b5a68")}">{I.get(dept) or E(name[:1])}</span>'


FOUND = lambda k: []  # 每次画页面时换成真的：没有专门附图的，从来源里找
LOOK, MARK = {}, {}  # 每次画页面时填：各项目的图，没有图时用的 (字, 颜色)
src = lambda x: E(quote(x))
emoji = lambda i: "" if not i or any(c.isalnum() for c in i) else " em"  # 表情本身有颜色，放大、不调淡


def pico(p):
    """项目图标：自己的图，或者名字的首字配这个项目的颜色。圆的是部门，方的是项目。图载不出来时，页面脚本会换成首字。"""
    i, (m, c) = LOOK.get(p["id"], {}).get("icon") or "", MARK.get(p["id"]) or (p["name"][:1], "#5b5a68")
    return (f'<span class="ico pi im" style="--h:{c}" data-m="{E(m)}"><img src="{src(i)}" alt=""></span>' if i.startswith("img/")
            else f'<span class="ico pi{emoji(m)}" style="--h:{c}">{E(m)}</span>')


def cover(p):
    """封面：自己的图；没有就用放大虚化的图标；再没有是这个项目的颜色和首字。首字一直垫在下面，图载不出来就露出来。"""
    c, i = LOOK.get(p["id"], {}).get("cover") or "", LOOK.get(p["id"], {}).get("icon") or ""
    m, h = MARK.get(p["id"]) or (p["name"][:1], "#5b5a68")
    blur = i.startswith("img/") and not c
    pic = f'<img src="{src(c)}" alt="" loading="lazy">' if c.startswith("img/") else f'<img class="bl" src="{src(i)}" alt="">{pico(p)}' if blur else ""
    return f'<div class="cv" aria-hidden="true" style="background:{looks.paint(c if c.startswith("#") else h)}">{"" if blur else f"""<i class="{emoji(m).strip()}">{E(m)}</i>"""}{pic}</div>'


def face(s, k):
    """这件事是哪个项目的；不归哪个项目的，看是哪个部门、还是合伙人提的。"""
    if p := s["projects"].get(k["project"]):
        return pico(p)
    d = next((n for n in (s["org"].get(i, {}) for i in ([k["by"], *co.ancestors(s, k["by"])] if k.get("by") in s["org"] else [])) if n.get("level") == "dept"), None)
    return ico(d["id"], d["name"]) if d else f'<span class="ico" style="--h:#c8430f">{I["user"]}</span>'


def depts(s):
    return [n for n in s["org"].values() if n["level"] == "dept" and n["status"] != "left"]


def say(key, text, label, cls="", attr=""):
    """点一下就把 text 放进答复里。"""
    return f'<button type="button" aria-pressed="false" class="{cls}" data-k="{E(key)}" data-say="{E(text)}"{attr}>{E(label)}</button>'


said = co.said


def reply(m):
    """用户那句话里，冒号后面的答复。"""
    return re.split("：|: ", m["text"])[-1]


def view(s, y, p):
    """一个项目对用户来说是什么情况：分到哪组、一句话说明、下一步。"""
    d, st = y.get(p["src"], {}), p["state"]
    last = max(y.get("_touch", {}).get(p["id"], "") or "", d.get("last", "") or "")
    idle = (co.now().date() - dt.date.fromisoformat(last)).days if last else d.get("stale")
    p0 = (d.get("bugs") or {}).get("P0", 0)
    step = re.sub(r"^G\d+\.T\d+\s*", "", (d.get("next") or "").replace("`", ""))
    asks = [k for _, _, k in co.todo_list(s) if k["project"] == p["id"] and k["kind"] != "info"]
    mine = [i for i in (co.opening(s) or {}).get("opens", []) if (co.home_project(s, i) or {}).get("id") == p["id"]]
    quiet = _("没有进度记录") if idle is None else _("{} 天没动", idle)
    if st in ("done", "paused", "archived"):
        g, why = "off", co.P_STATES[st]
    elif mine and not asks:
        g, why = "you", _("等你开「{}」的对话", co.chat_parts(s, mine[0])[-1])
    elif asks or d.get("next_s") == "wait" and not said(s, p, d):
        g, why = "you", _("等你确认「{}」", step) if d.get("next_s") == "wait" and not said(s, p, d) else asks[0]["title"]
    elif p0:
        g, why = "bad", _("{} 个严重问题没修", p0)
    elif st in ("idea", "check", "ready"):
        g, why = "plan", co.P_STATES[st]
    elif d.get("next_s") == "wait":
        g, why = "go", _("「{}」你答复了，等负责人接着做", step)
    elif step and idle is not None and idle <= 14 or st == "active" and idle is not None and idle <= 14:
        g, why = "go", _("今天动过") if not idle else _("{} 天前动过", idle)
    elif st == "live":
        g, why = "live", _("没有要处理的")
    else:
        g, why = "stale", quiet
    a = d.get("steps") or {}
    pct = a["done"] / a["all"] * 100 if a.get("all") else d.get("pct")
    nxt = step if d.get("next_s") != "wait" else ""
    return {"g": g, "why": why, "next": nxt or ("" if step else p["goal"]), "pct": pct, "p0": p0, "last": last, "idle": 999 if idle is None else idle}


def card(pic, title, sub, key, head, opts, foot, go, media="", talk=""):
    """等用户的事都是这一种卡片：要定什么，附的图和视频，选项，问过的话，一直在的输入框，急不急，去哪办。opts 是 [(说法, 按钮上的字, 样式)]。"""
    o = "".join(say(key, *x) for x in opts)
    box = f'<input class="why" data-w="{E(key)}" data-q="{E(head)}" maxlength="200" autocomplete="off">'
    if re.fullmatch(r"A\d+", key):  # 账本里的待办能提问；别处读来的步骤没有地方写回答
        box = f'<div class="sayb">{box}<button type="button" class="askb" data-ask="{E(key)}" hidden>{_("提问")}</button></div>'
    return (f'<article class="ask{" md" if media else ""}" data-id="{E(key)}"><div class="t">{pic}<div><b>{E(title)}</b>' + (f"<small>{E(sub)}</small>" if sub else "") + f"</div></div>{media}"
            + (f'<div class="opts">{o}</div>' if o else "") + talk + box + f'<div class="f"><span>{E(up(foot))}</span>{go}</div></article>')


def shot(path, name, below=""):
    """一张图、一段视频或声音：能直接看，也写着在哪。"""
    p, kind = Path(path), co.MEDIA.get(Path(path).suffix.lower(), "img")
    url, name = "file://" + quote(path), name or p.stem
    see = f"{os.environ['CO_SEE']}:{quote(path)}" if os.environ.get("CO_SEE") else url
    if co.fenced(p):  # 「文稿」「桌面」里的一读就弹权限询问，只给路径
        show = ""
    elif not co.viewable(p):
        name, show = _("{}（文件不在了）", name), ""
    else:
        show = {"img": f'<button type="button" class="zoom" data-zoom="{see}" data-name="{E(name)}" aria-label="{E(_("放大看：{}", name))}"><img loading="lazy" src="{see}" alt="{E(name)}"></button>',
                "video": f'<video controls playsinline preload="metadata" src="{see}#t=0.1" aria-label="{E(name)}"></video>', "audio": f'<audio controls preload="metadata" src="{see}" aria-label="{E(name)}"></audio>'}[kind]
    ways = (f'<a href="{url}">{_("打开文件")}</a>' if show else "") + f'<button type="button" data-copy="{E(path)}" title="{E(path)}">{_("复制路径")}</button>'
    return f'<figure class="{kind}">{show}<figcaption><b>{E(name)}</b><span>{ways}</span></figcaption>{below}</figure>'


def bare_opt(x):
    """「通过，近景一盘」在图下面只写「近景一盘」。"""
    head = _("通过，{}", "")
    return x[len(head):] if x.startswith(head) else x


def shots(k, opts):
    """卡片上直接看的东西。选项带图的，按钮就在图下面。返回 (这一块, 剩下没带图的选项)。"""
    pics, xs, rest = k.get("pics") or {}, k.get("show") or ([] if k.get("pics") else FOUND(k)), []
    out = [shot(f, t) for f, t in xs]
    for n, x in enumerate(opts, 1):
        if str(n) in pics:
            out.append(shot(pics[str(n)], bare_opt(k["options"][n - 1]) + (_("（建议）") if x[2] else ""), f'<div class="opts">{say(k["id"], x[0], _("选这个"), x[2])}</div>'))  # 「建议」跟着名字，按钮窄，放不下
        else:
            rest.append(x)
    if len(xs) % 2 and len(out) > len(xs):                             # 要选的几张并排，前面单出来的一件占整行
        out[len(xs) - 1] = out[len(xs) - 1].replace('<figure class="', '<figure class="w ', 1)
    return f'<div class="shots{" n2" if len(out) > 1 else ""}">{"".join(out)}</div>' if out else "", rest


def talk(s, k):
    """用户在卡片上问的，和回答。只留最近几句，早的收起来。"""
    qa = k.get("qa") or []
    if not qa:
        return ""
    row = lambda x: (f'<div class="bub me">{E(x["text"])}<small>{E(x["t"][5:])}</small></div>' if x["who"] == "user"
                     else f'<div class="bub">{E(x["text"])}<small>{E(s["org"].get(x["who"], {}).get("name") or _("合伙人"))}{_("，")}{E(x["t"][5:])}</small></div>')
    old, new = qa[:-4], qa[-4:]
    wait = f'<div class="bub wt">{_("问过去了，等回答") if not co.asked(k)[-1].get("got") else _("看到了，正在查")}</div>' if co.asked(k) else ""
    return '<div class="thr">' + (f'<details><summary>{_("前面还有 {} 句", len(old))}</summary>{"".join(map(row, old))}</details>' if old else "") + "".join(map(row, new)) + wait + "</div>"


def go_do(s, k, at=""):
    """「去完成」去哪：写明的去处；外面来的线索去那个东西；别的去办这件事的对话。要看的成品没有自己的对话，就直接打开成品；都没有就去项目页。"""
    if k.get("book") or k.get("up"):
        return f'<a href="#rules">{_("打开「记忆」页")}</a>'
    t, chat = _("去完成"), chat_url(co.ask_chat(s, k))
    return (link(k["link"], t) or (link(k["source"], t) if k.get("lead") else "")
            or (f'<a href="{chat}">{t}</a>' if chat else find_link(k["source"], t) or (f'<a href="#p/{E(k["project"])}">{t}</a>' if k["project"] in s["projects"] and k["project"] != at else "")))


def open_rows(s, ids):
    """要开的新对话，一个一行：去开、复制提示词。"""
    out = ""
    for i in ids:
        p, text, k, d = co.home_project(s, i), co.chat_prompt(s, i), co.ai_of(s, i), co.work_dir(s, i)
        url = co.new_chat_url(k, d, text)
        go = f'<a href="{E(url)}">{_("去开") if k == co.main_ai(s) else _("去 {} 开", ai.name(k))}</a>' if url else ""
        out += (f'<div class="nw">{pico(p) if p else ico(i, s["org"][i]["name"])}<div class="m"><b>{E(co.chat_title(s, i, s["org"][i]["ticket"]["tag"]))}</b>'
                f'<small>{E(d.replace(str(Path.home()), "~", 1) + ("" if url else " · " + _("在 {} 里开", ai.name(k))))}</small></div>{go}<button type="button" data-copy="{E(text)}">{_("复制提示词")}</button></div>')
    return f'<div class="news">{out}</div>'


def open_card(s, row, at=""):
    """开新对话：看板上只有一张，项目页里只列这个项目的。"""
    k = row[2]
    ids = [i for i in k["opens"] if not at or (co.home_project(s, i) or {}).get("id") == at]
    if not ids:
        return ""
    foot = _("发出去以后，这一行会自己消失") if all(co.new_chat_url(co.ai_of(s, i), "/", "") for i in ids) else _("没有「去开」的，新开一个对话，把提示词贴进去")
    opts = [] if at else [(_("{} 选 {}：{}", k["id"], 1, k["options"][0]), k["options"][0], "")]
    return (f'<article class="ask wide"><div class="t"><span class="ico" style="--h:#c8430f">{I["send"]}</span><div><b>{E(_("开 {} 个新对话", len(ids)))}</b>'
            f'<small>{E(_("提示词都写好了，点「去开」，看一眼再发出去"))}</small></div></div>{open_rows(s, ids)}<div class="f"><span>{E(foot)}</span>'
            + "".join(f'<div class="opts">{say(k["id"], *x)}</div>' for x in opts) + "</div></article>")


def side_card(s, row, at=""):
    """侧边栏里要用户动手的：把对话移到分区，或者删掉用不着的。都是一个项目一行，写清是哪些对话。"""
    k, rows = row[2], {}
    if k.get("files"):
        for i in k["files"]:
            rows.setdefault(co.home_project(s, i)["id"], []).append((co.chat_title(s, i), co.section_of(s, i), s["org"][i]["session"]))
    else:
        for n, x in co.advisors(s, "ready"):
            rows.setdefault((co.home_project(s, n["id"]) or {}).get("id", ""), []).append((co.past_title(s, n["id"], x), "", ""))
    out, num = "", 0
    for pid, xs in rows.items():
        if at and pid != at:
            continue
        p, num = s["projects"].get(pid), num + len(xs)
        names = _("、").join(x[0] for x in xs)
        big, small = (names, _("移到{}", xs[0][1])) if xs[0][1] else (p["name"] if p else _("全公司"), names)
        go = f'<a href="{chat_url(xs[0][2])}">{_("看对话")}</a>' if xs[0][2] else ""
        out += f'<div class="nw">{pico(p) if p else ico("partner", _("公司"))}<div class="m"><b>{E(big)}</b><small>{E(small)}</small></div>{go}</div>'
    if not out:
        return ""
    if k.get("files"):
        title, sub = _("移 {} 个对话到项目的分区", num), _("在侧边栏里拖进去；缩在别的对话下面的，点它的菜单移")
        foot, opts = _("不急"), [] if at else [(_("{} 选 {}：{}", k["id"], n, x), x, "") for n, x in enumerate(k["options"], 1)]
    else:
        title = _("删 {} 个旧对话", num)
        sub = _("交接都验过了，删了能腾出空间。在侧边栏搜「可删除」，或者让合伙人列好名单、你确认后由它删")
        foot, opts = _("只删对话，分区留着给新对话用") if co.keep_section(s, co.advisors(s, "ready")) else _("不急"), [] if at else [(_("{}：{}", k["id"], _("办好了")), _("办好了"), "")]
    return (f'<article class="ask wide"><div class="t"><span class="ico" style="--h:#c8430f">{I["send"]}</span><div><b>{E(title)}</b><small>{E(sub)}</small></div></div>'
            f'<div class="news">{out}</div><div class="f"><span>{E(up(foot))}</span><div class="opts">' + "".join(say(k["id"], *x) for x in opts) + "</div></div></article>")


def ask_card(s, row, at=""):
    score, why, k = row
    if k.get("opens"):
        return open_card(s, row, at)
    if k.get("files") or k.get("chats") and co.advisors(s, "ready"):
        return side_card(s, row, at)
    if k["options"]:
        opts = [(_("{} 选 {}：{}", k["id"], i, x), x + (_("（建议）") if x == k["best"] else ""), "best" if x == k["best"] else "") for i, x in enumerate(k["options"], 1)]
    else:
        opts = [(_("{}：{}", k["id"], x), x, "") for x in ([_("办好了")] if k["kind"] in ("self", "confirm") else [])]
    why = _("，").join(x for x in why.split(_("，")) if x and x != _("马上"))
    lab = "" if k["due"] else _("今天就要") if score >= 100 else _("这几天") if score >= 40 else _("不急")  # 有截止日期就只说日期
    sub = s["projects"].get(k["project"], {}).get("name", "") or (k["source"] if k.get("lead") and not link(k["source"]) else "")
    media, opts = shots(k, opts)
    return card(face(s, k), k["title"], sub, k["id"], k["id"], opts, _("，").join(x for x in (lab, why) if x), go_do(s, k, at), media, talk(s, k))


def step_head(p, d):
    return _("{} {}「{}」", p["name"], d.get("ver", ""), d.get("next", ""))


def step_card(s, p, d):
    """项目做完一步，等用户确认。答复过的也能再改。"""
    m = said(s, p, d)
    return card(pico(p), d.get("next", ""), f"{p['name']} {d.get('ver', '')}".strip(), "S-" + p["id"], step_head(p, d), [(step_head(p, d) + _("：") + x, x, "") for x in (_("可以，往下走"), _("要改"))],
                _("{} 答复过：{}。想改就再答一次", m["t"][5:], reply(m)) if m else _("等你确认"), f'<a href="#p/{E(p["id"])}/flow">{_("看详情")}</a>')


def split(act):
    """急的和不急的。"""
    return [r for r in act if r[0] >= 40], [r for r in act if r[0] < 40]


def waiting(s, y):
    """进度来源里写着等用户确认的步骤。"""
    return [(p, y[p["src"]]) for p in s["projects"].values() if y.get(p["src"], {}).get("next_s") == "wait" and p["state"] not in ("done", "paused", "archived")]


def forecast(plan):
    """照现在的速度，重置前会用到多少。返回 (一句话, 画图用的数)。"""
    if "used" not in plan:
        return _("还没查过用量"), None
    a, z, n = co.parse_ts(plan["week_start"]), co.parse_ts(plan["resets"]), co.parse_ts(plan["t"])
    h, u, cap = (n - a).total_seconds() / 3600, plan["used"], plan["cap"]
    d = {"start": plan["week_start"], "h": h, "used": u, "cap": cap, "end": None}
    when = lambda t: _("{} {} 点", _(WEEK[t.weekday()]), t.hour)
    if co.now() >= z:
        return _("这一周已经重置，等下一次查用量"), None
    if u >= cap:
        return _("到停线了，{}停工到{}重置，外包的活照做", ai.name(plan["ai"]), when(z)), d
    if h < 12:
        return _("刚重置，还看不出快慢。{}再重置", when(z)), d
    d["end"] = u / h * 168
    if d["end"] <= cap:
        return _("照现在的速度，{}重置时用到约 {:.0f}%，够用", when(z), d['end']), d
    hit = a + dt.timedelta(hours=cap / (u / h))
    return _("照现在的速度，{}就会碰到停线", when(hit)), d


def bag(s):
    """点过的选项攒在这里，选了才浮出来。"""
    boss = s["org"]["partner"].get("session")
    return (f'<div class="bagw none" role="status"><div class="bag"><span class="tile">{I["send"]}</span><div><b id="bagt"></b><small id="bags"></small></div>'
            f'<button type="button" id="copy" hidden>{_("复制")}</button>{f"""<a id="go" href="{chat_url(boss)}">{_("去对话")}</a>""" if boss else """<span id="go"></span>"""}</div></div>')


def stale(plan):
    return _("这是 {} 查的，合伙人下次醒来会更新。", E(plan["t"][5:])) if "used" in plan and plan["mode"] == "unknown" else ""


def settings(s, plan):
    c = s["config"]
    if "used" in plan:
        u, cap = min(plan["used"], 100), plan["cap"]
        use = (f'<div class="ends"><span><small>{_("已用")}</small>{u:g}%</span><span><small>{up(_("停线"))}</small><output id="capv">{cap}</output>%</span></div>'
               f'<div class="sl"><i></i><i class="f" style="width:{u:g}%"></i><b style="left:{u:g}%"></b>'
               f'<input id="cap" type="range" min="0" max="100" step="5" value="{cap}" data-now="{cap}" aria-label="{_("停线")}"></div>'
               f'<div class="note">{_("公司用到停线就停，剩下的留给你。拖右边的圆点可以改。")}{stale(plan)}</div>')
    else:
        use = f'<div class="note">{_("还没查过用量")}</div>'
    mine = [p for p in s["projects"].values() if p["state"] in co.LIVE]
    auto = [p for p in mine if p["auto"]]
    tell = _("负责人的对话开着时，项目本来就自己往下做。打开这个，对话都停着的时候公司也会定时醒来接着做，遇到要你定的才停。")
    if c["autopilot"]:
        tell += _("上次值班 {}。", s['last_tick'][5:]) if s["last_tick"] else _("还没设定时叫醒，要去对话里说一声才会自己动。")
    sw = lambda k, on, a, b, text: (f'<button type="button" class="sw" role="switch" aria-checked="{"true" if on else "false"}" data-k="{E(k)}" '
                                    f'data-on="{E(a)}" data-off="{E(b)}"><i></i>{E(text)}</button>')
    looks = "".join(f'<button type="button" data-look="{k}" aria-pressed="false">{v}</button>' for k, v in {"": _("跟随系统"), "light": _("浅色"), "dark": _("深色")}.items())
    tongue = "".join(f'<button type="button" data-say="{E(_("语言换成 {}", v))}" data-k="lang" data-cur="{"1" if k == lang.now else ""}" aria-pressed="false">{E(v)}</button>' for k, v in langs().items())
    return ('<div class="set">'
            f'<div class="card"><h2>{_("每周额度")}</h2>{use}</div>'
            f'<div class="card"><h2>{up(_("自动运行"))}</h2>{sw("auto", c["autopilot"], _("打开自动运行"), _("关掉自动运行"), up(_("自动运行")))}<div class="note">{E(tell)}</div>'
            + (f'<details class="more"><summary>{_("自动往下做的项目：{} 个开着，{} 个关着", len(auto), len(mine) - len(auto))}</summary>' + "".join(sw("P-" + p["id"], p["auto"], _("「{}」打开自动运行", p["name"]), _("「{}」关掉自动运行", p["name"]), p["name"]) for p in sorted(mine, key=lambda p: p["auto"])) + "</details>" if mine else "") + "</div>"
            f'<div class="card"><h2>{_("记忆")}</h2>{sw("learn", c["learn"], _("打开自动整理规则"), _("关掉自动整理规则"), _("自动整理规则"))}<div class="note">{_("由 AI 记录员读取你在各部门对话和看板上说的话，把对成品的意见整理成规则。私密项目的对话不读取。")}</div></div>'
            f'<div class="card"><h2>{_("外观")}</h2><div class="pills" id="looks">{looks}</div></div>'
            f'<div class="card"><h2>{up(_("语言"))}</h2><div class="pills" id="langs">{tongue}</div><div class="note">{_("看板、命令、公司的规矩和写给用户的话都跟着换。以前的记录还是原来的语言。")}</div></div></div>')


def home(s, V, act, wait, tip):
    ds = ""
    for d in depts(s):
        g = [V[p["id"]]["g"] for p in s["projects"].values() if p["dept"] == d["id"]]
        k = next((k for k in ("you", "bad", "go", "stale", "plan", "live") if k in g), None)
        txt = {"you": _("个等你"), "bad": _("个有问题"), "go": _("个在推进"), "stale": _("个停着没动"), "plan": _("个没开工"), "live": _("个已上线")}
        ds += (f'<button type="button" data-only="{E(d["id"])}" data-g="{k or ""}">{ico(d["id"], d["name"])}<b>{E(d["name"])}</b>'
               f'<small>{f"{g.count(k)} {txt[k]}" if k else _("没有项目")}</small></button>')
    hot, cool = split(act)
    feat = "".join(([ask_card(s, r) for r in hot] + [step_card(s, p, d) for p, d in wait] + [ask_card(s, r) for r in cool])[:3]) or f'<div class="card">{_("都处理完了，没有等你的事")}</div>'
    look = sorted((p for p in s["projects"].values() if V[p["id"]]["g"] in ("bad", "go")), key=lambda p: (V[p["id"]]["g"] != "bad", V[p["id"]]["idle"]))[:4]
    rows = ""
    for p in look:
        v, sid = V[p["id"]], s["org"].get(p["id"], {}).get("session")
        rows += (f'<div>{pico(p)}<div class="m"><b title="{E(p["name"])}"><a href="#p/{E(p["id"])}">{E(p["name"])}</a></b><small title="{E(v["next"])}">{E(v["why"] if v["g"] == "bad" else v["next"])}</small></div>'
                 + (f'<a class="btn" href="{chat_url(sid)}">{_("去对话")}</a>' if sid else "") + "</div>")
    boss = s["org"]["partner"].get("session")
    ppl = (f'<a href="{chat_url(boss)}">{_("合伙人")}</a>' if boss else "") + "".join(f'<a href="{chat_url(n["session"])}">{E(lead(s, n))}</a>' for n in s["org"].values() if n["level"] == "project" and n.get("session") and n["status"] != "left")
    n = len(act) + len(wait)
    return (f'<div class="depts">{ds}</div><div class="hd"><h2>{_("先处理这几件")}</h2><button type="button" data-go="asks">{_("全部 {} 件", n)}</button></div><div class="feat">{feat}</div>'
            f'<div class="half"><div><div class="hd"><h2>{_("项目动态")} 🔥</h2><button type="button" data-go="projects">{_("全部项目")}</button></div><div class="hot">{rows or _("最近没有项目在动")}</div></div>'
            f'<div><div class="hd"><h2>{_("本周额度")}</h2><button type="button" data-go="usage">{_("看用量")}</button></div><p class="say">{E(tip)}</p><div class="chart"></div></div></div>'
            + (f'<div class="hd"><h2>{_("找人聊")}</h2><button type="button" data-go="people">{_("全部人事")}</button></div><div class="btns">{ppl}</div>' if ppl else ""))


def lead(s, n):
    return s["projects"][n["id"]]["name"]


def asks(s, act, wait, info, sent=(), told=()):
    hot, cool = split(act)
    feat = lambda xs: f'<div class="feat">{"".join(xs)}</div>'
    out = feat(ask_card(s, r) for r in hot) if hot else ""
    if wait:
        out += f"<h3>{_('等你确认的项目进展')}</h3>" + feat(step_card(s, p, d) for p, d in wait)
    if cool:
        out += f"<h3>{_('不急的')}</h3>" + feat(ask_card(s, r) for r in cool)
    if sent or told:
        row = lambda icon, name, m: f'<div class="li">{icon}<div class="m"><b>{name}</b><div class="small">{E(reply(m))}{_("，")}{E(m["t"][5:])}</div></div></div>'
        out += f"<h3>{_('你答复过的，等负责人接着做')}</h3>" + "".join(row(face(s, k), E(k["title"]), m) for k, m in told) + "".join(
            row(pico(p), f'<a href="#p/{E(p["id"])}/flow">{E(p["name"])}</a>', said(s, p, d)) for p, d in sent)
    if info:
        out += f"<h3>{_('告诉你一声')}</h3>" + "".join(f'<div class="li"><div class="m">{E(k["title"])}</div>{link(k["source"])}</div>' for _, _, k in info)
    return out or f'<div class="card">{_("都处理完了，没有等你的事")}</div>'


def todo_of(s, y, p, act):
    """这个项目等用户处理的卡片。项目页里摆的、项目卡片右上角数的，是同一份。"""
    d = y.get(p["src"], {})
    held = d.get("next_s") == "wait" and p["state"] not in ("done", "paused", "archived") and not said(s, p, d)
    return [x for x in [step_card(s, p, d) if held else "", *(ask_card(s, r, p["id"]) for r in act if r[2]["project"] == p["id"] or r[2].get("opens") or r[2].get("files") or r[2].get("chats"))] if x]


def project(s, p, v):
    sid = s["org"].get(p["id"], {}).get("session")
    doing = [t["title"] for t in s["tasks"].values() if t["project"] == p["id"] and t["state"] == "doing"]
    name, on = p["name"], p["auto"]
    auto = "" if v["g"] == "off" else (f'<button type="button" class="sw" role="switch" aria-checked="{"true" if on else "false"}" data-k="P-{E(p["id"])}" '
                                       f'data-on="{_("「{}」打开自动运行", E(name))}" data-off="{_("「{}」关掉自动运行", E(name))}"><i></i>{_("自动跑")}</button>')
    return (f'<div class="card p" data-g="{v["g"]}" data-dept="{E(p["dept"])}" data-text="{E(" ".join((name, p["id"], v["next"], p["note"], p["goal"])).lower())}">'
            + (f'<a class="nb" href="#p/{E(p["id"])}" aria-label="{_("{}：{} 件待办", E(name), v["n"])}" title="{_("{} 件待办，点开处理", v["n"])}">{v["n"]}</a>' if v.get("n") else "")
            + f'<button type="button" class="pinb" data-pin="{E(p["id"])}" aria-pressed="false" aria-label="{_("置顶 {}", E(name))}" title="{_("置顶")}">{I["pin"]}</button>'
            f'{cover(p)}<div class="in"><div class="h">{pico(p)}<div><b title="{E(name)}"><a href="#p/{E(p["id"])}">{E(name)}</a></b><span class="st"><i class="dot {GROUPS[v["g"]][1]}"></i><span class="clip">{E(v["why"])}</span></span></div></div>'
            + (f'<div class="clip next" title="{E(v["next"])}">{_("正在做：") + E(doing[0]) if doing else E(v["next"])}</div>' if doing or v["next"] not in ("", name) else "")
            + (f'<div class="bar" role="img" aria-label="{_("进度 {:.0f}%", v["pct"])}" title="{_("进度 {:.0f}%", v["pct"])}"><i style="width:{v["pct"]:.0f}%"></i></div>' if v["pct"] is not None and v["g"] != "live" else "")
            + f'<div class="foot">{auto or "<span></span>"}{f"""<a class="btn" href="{chat_url(sid)}">{_("去对话")}</a>""" if sid else ""}</div></div></div>')


def trim(s):
    """收了尾的项目不画：卡片、人事、待办里都没有。归档的只在项目页最下面留一行。"""
    out = {p["id"] for p in s["projects"].values() if p.get("end")}
    return {**s, "projects": {i: p for i, p in s["projects"].items() if i not in out}, "tasks": {i: t for i, t in s["tasks"].items() if t["project"] not in out},
            "asks": {i: k for i, k in s["asks"].items() if k["project"] not in out}}


def boxes(ps):
    """归档的：哪天收的，包多大。"""
    if not ps:
        return ""
    import wrapup
    when = lambda p: (p.get("archived") or {}).get("t", "")[:10]
    size = lambda p: _("源码包 {}", wrapup.human(p["pack"]["size"])) if p.get("gone") and p.get("pack") else _("没有文件夹") if p.get("gone") else _("还没收拾完，合伙人会接着办") if p.get("stuck") else _("正在打包")
    rows = "".join(f'<div class="li">{pico(p)}<div class="m"><b>{E(p["name"])}</b><div class="small">{E(when(p) + _("，") + size(p))}</div></div></div>' for p in sorted(ps, key=when, reverse=True))
    return f'<section class="arc"><div class="hd"><h2>{up(_("归档"))}</h2>{link(co.ROOT / "archive", _("打开归档文件夹"))}</div><div class="grid">{rows}</div></section>'


def adding(s):
    """点「新增」提过、还没办好的，写明走到哪了。"""
    how = lambda m: _("合伙人收到了，正在安排") if m.get("got") else _("等合伙人处理")
    return "".join(f'<div class="li new"><i class="dot amber"></i><div class="m"><b>{E(co.short(m["text"], 120))}</b><div class="small">{E(_("{} 提的，{}", m["t"][5:16], how(m)))}</div></div></div>'
                   for m in s["inbox"] if m["state"] == "open" and m["key"].startswith("N-"))


def add_box():
    """「新增」的弹窗：选一类，写需求，交给合伙人。"""
    tips = {"project": (_("做一件有明确结果的事。公司先查可行性，再立项开工。"), _("想做什么，要什么结果？已经有文件夹的，把路径也写上")),
            "tool": (_("长期替别的项目办同一类事，例如统一上传视频。"), _("它替哪些项目办什么事，怎样算办好？")),
            "dept": (_("管同一类项目，例如软件部。"), _("它管哪一类项目？要移进来的项目也写上")),
            "any": (_("只写需求，由合伙人决定怎么安排。"), _("想要什么？"))}
    pills = "".join(f'<button type="button" data-add="{k}" data-h="{E(h)}" data-p="{E(p)}" aria-pressed="false">{E(co.ADDS[k])}</button>' for k, (h, p) in tips.items())
    return (f'<dialog class="addb" id="addb" aria-labelledby="addh"><form><h2 id="addh">{_("新增")}</h2><div class="pills" role="group" aria-label="{_("新增什么")}">{pills}</div><p class="small" id="addt"></p>'
            f'<textarea id="addx" maxlength="1800" rows="6" aria-label="{_("描述需求")}"></textarea><p class="small">{_("提交后由合伙人安排。需要你决定的，会出现在待办里。")}</p><p class="err" id="adde" role="alert" hidden></p>'
            f'<div class="btns"><button type="button" id="addn">{_("取消")}</button><button type="submit" class="pri" id="addy">{_("提交")}</button></div></form></dialog>')


def projects(s, V, kept=()):
    pick = lambda k, d: f'<div class="pills" data-f="{k}">' + "".join(f'<button type="button" data-v="{E(v)}" aria-pressed="false">{E(n)}</button>' for v, n in d.items()) + "</div>"
    out = (f'<div class="seek" id="seek"><label class="find">{I["find"]}<input id="q" type="search" placeholder="{_("搜项目名或进度")}" aria-label="{_("搜索项目")}" aria-controls="pop" autocomplete="off"></label><div id="picked"></div>'
           f'<div class="pop" id="pop" hidden><div class="lab">{_("部门")}</div>{pick("d", {"": _("全部"), **{d["id"]: d["name"] for d in depts(s)}})}'
           f'<div class="lab">{_("情况")}</div>{pick("g", {"": _("全部"), **{k: v[0] for k, v in GROUPS.items()}})}</div></div>')
    cols = ""
    for g, (name, c) in GROUPS.items():
        if g == "bad":
            continue  # 有严重问题的排在「在推进」最前面，不单占一列
        ps = sorted((p for p in s["projects"].values() if V[p["id"]]["g"] in ((g, "bad") if g == "go" else (g,))), key=lambda p: (V[p["id"]]["g"] != "bad", V[p["id"]]["idle"], p["name"]))
        if ps:
            fold = f'<button type="button" class="fold" aria-expanded="false" aria-label="{name}{_("，点开看")}">' if g == "off" else ""
            cols += (f'<section class="dp{" shut" if fold else ""}" data-g="{g}">{fold}<h3><i class="dot {c}"></i>{name} <span>{len(ps)}</span></h3>{"</button>" if fold else ""}'
                     f'<div class="grid">{"".join(project(s, p, V[p["id"]]) for p in ps)}</div></section>')
    out += adding(s) + f'<div class="cols">{cols}</div>'
    return out + f'<div class="card" id="none" hidden>{_("没有对得上的项目，换个词，或去掉筛选")}</div>' + boxes(kept)


def can_give(s):
    """能交给哪几家：没停用的，和合伙人那家。"""
    return {k: n for k, n in ai.NAMES.items() if s["workers"][k]["on"] or k == co.main_ai(s)}


def org_data(s, V):
    """人事树：合伙人往下。解散的、暂停的项目不画。"""
    skip = {p["id"] for p in s["projects"].values() if V[p["id"]]["g"] == "off"}
    role = {"partner": _("管所有部门和项目"), "dept": _("部门"), "project": _("项目负责人"), "team": _("团队"), "staff": _("组员")}
    out, brief = {}, lambda n: "" if n.get("brief", "") in ("", "x") or n.get("brief", "").startswith("已有的") else n["brief"]
    for n in s["org"].values():
        if n["level"] == "user" or n["status"] == "left" or any(i in skip for i in [n["id"], *co.ancestors(s, n["id"])]):
            continue
        p, up = s["projects"].get(n["id"]), [n["id"], *co.ancestors(s, n["id"])]
        k, main = co.ai_of(s, n["id"]), co.main_ai(s)
        out[n["id"]] = {"n": p["name"] if p else n["name"], "r": (f"{ai.name(k)} · " if k != main else "") + role[n["level"]], "k": k, "to": n["level"] in ("dept", "project") and not (p and not p["share"]), "p": n["parent"] if n["level"] != "partner" else None, "s": n.get("session") or "",
                        "b": "" if p else brief(n).split("。")[0], "l": n["level"], "d": next((i for i in up if s["org"][i]["level"] == "dept"), ""),
                        "h": [[co.past_title(s, n["id"], x), x["session"]] for x in n.get("past", [])[::-1] if x.get("state") != "gone"]}
    out["x"] = {"n": _("外包"), "r": _("别家的 AI"), "p": "partner", "s": "", "b": "", "l": "x", "d": ""}
    for k, n in ai.NAMES.items():
        if k == co.main_ai(s):
            continue
        b = ai.GOOD[k] + ("" if ai.tool(k) else _("。这台电脑没装它的命令行，要你贴一下简报") if k == "gemini" else _("。这台电脑没装它的命令行，现在请不了"))
        out["x-" + k] = {"n": n, "r": _("能用") if s["workers"][k]["on"] else _("停用中"), "p": "x", "s": "", "b": b, "l": "x", "d": ""}
    return out


def own_steps(s, ts):
    """公司派的活画成步骤。并进新一版的不单列，写在接替它的那一件上。"""
    m = {"todo": "todo", "doing": "doing", "review": "doing", "waiting": "wait", "blocked": "block", "done": "done", "dropped": "skip"}
    before = lambda t: _("；前面几版：{}", _("、").join(o["title"] for o in s["tasks"].values() if o.get("into") == t["id"])) if any(o.get("into") == t["id"] for o in s["tasks"].values()) else ""
    return [{"l": t["title"], "s": "wait" if t["state"] == "review" and t["judge"] == "user" else m[t["state"]], "who": ai.name(t.get("worker") or co.who_does(s, t["workers"][0], t["owner"])), "do": t["done_when"],
             "note": (_("在等：{}。{} 再看", t["wait"], t["until"][5:]) if co.held(t) else t.get("evidence") or t.get("summary", "")) + before(t), "lane": None, "t": t.get("finished", "")} for t in ts if not t.get("into")]


def versions(s, p, d, ts):
    """这个项目的每一版，早的在前，最后一个是现在的：[{v, t: 叫什么, s: 哪天开始, e: 哪天做完, flow}]。
    来源里有的照来源；没有来源的，用负责人记的版本号。公司派的活，做完的按登记时间归到当时那一版。"""
    src_ = [{"v": x.get("ver", ""), "t": x.get("title", ""), "s": x.get("start", ""), "e": x.get("end", ""), "flow": x.get("flow") or []} for x in d.get("vers") or []]
    if not src_:
        own = p.get("vers") or []
        src_ = [{"v": x["v"], "t": x.get("title", ""), "s": x["t"], "e": own[n + 1]["t"] if n + 1 < len(own) else "", "flow": []} for n, x in enumerate(own)]
    if not src_ or d.get("ver") and all(x["v"] != d["ver"] for x in src_):
        src_.append({"v": d.get("ver", ""), "t": "", "s": "", "e": "", "flow": []})
    now_ = next((x for x in src_ if x["v"] == d.get("ver")), src_[-1]) if d.get("ver") else src_[-1]
    src_ = [x for x in src_ if x is not now_] + [now_]
    now_["flow"], now_["e"] = d.get("flow") or now_["flow"], now_["e"] if d.get("vers") else ""
    dated = sorted((x for x in src_ if x["s"]), key=lambda x: x["s"])
    for t in ts:
        # 没做完的都算现在这一版；两版中间登记的，算后一版
        at = now_ if t["state"] not in ("done", "dropped") else next((x for x in reversed(dated) if x["s"] <= t["t"] and (not x["e"] or t["t"] <= x["e"])), None) or next((x for x in dated if x["s"] > t["t"]), now_)
        at.setdefault("ts", []).append(t)
    for x in src_:
        if st := own_steps(s, x.pop("ts", [])):
            x["flow"] = [*x["flow"], {"name": _("公司派的活"), "steps": st}]
    return [x for x in src_ if x["flow"] or x is now_]


def project_data(s, y, V, CARDS):
    """详情页的数据。"""
    name = {d["id"]: d["name"] for d in depts(s)}
    out = {}
    for p in s["projects"].values():
        d, v = y.get(p["src"], {}), V[p["id"]]
        ts = [t for t in s["tasks"].values() if t["project"] == p["id"] and not t.get("plan")]
        vers = versions(s, p, d, ts)
        held = d.get("next_s") == "wait" and v["g"] != "off"
        step, done = step_card(s, p, d) if held else "", said(s, p, d)
        cards = "".join(CARDS[p["id"]])
        out[p["id"]] = {"n": p["name"], "d": p["dept"], "dn": name.get(p["dept"], ""), "g": v["g"], "gn": GROUPS[v["g"]][0], "why": v["why"], "next": v["next"], "pct": v["pct"],
                        "note": p["note"], "goal": p["goal"] if p["goal"] != p["name"] else "", "auto": p["auto"], "s": s["org"].get(p["id"], {}).get("session") or "",
                        "ic": pico(p), "cv": cover(p), "asks": cards, "told": step if done else "", "skills": skill_box(s, p) if v["g"] != "off" else "", "ver": vers[-1]["v"], "vers": vers if len(vers) > 1 else [], "wait": d.get("next", "") if held else "", "head": step_head(p, d) if held else "",
                        "flow": vers[-1]["flow"], "fb": d.get("fb", []), "ops": d.get("ops", [])}
        if x := done:
            out[p["id"]]["said"] = [reply(x) if x["key"][0] == "S" else _("要一份分步计划"), x["t"][5:]]
    return out


def others(s, plan):
    """外包各家用了多少。没查过的不列。"""
    return "".join(f'<div class="small">{_("{}：{}", ai.name(k), co.usage_plan(s, k)["why"])}</div>' for k in s["usage"] if k != plan.get("ai"))


def usage(s, plan, tip):
    auto = [p for p in s["projects"].values() if p["auto"] and p["state"] in co.LIVE]
    who = {p["id"]: co.ai_of(s, p["id"]) for p in auto}  # 各家的额度各分各的
    W = lambda k: sum(p["weight"] for p in auto if who[p["id"]] == k) or 1
    used = lambda p: (lambda n: _("这周用了 {0:.0f} 万 token", n / 1e4, n / 1e3))(co.spent(s, p["id"], co.usage_plan(s, who[p["id"]]).get("week_start") or "0", who[p["id"]]))
    rows = "".join(f'<tr><td>{E(p["name"])}{E("（" + ai.name(who[p["id"]]) + "）") if co.split_up(s) else ""}</td><td class="d">{_("分到 {:.0f}%", p["weight"] / W(who[p["id"]]) * 100)}</td><td class="d">{used(p)}</td></tr>' for p in auto)
    return (f'<div class="card"><p class="say">{E(tip)}</p><div class="small">{stale(plan)}</div><div class="chart big"></div>{others(s, plan)}<div class="btns" style="margin-top:12px"><button type="button" data-go="set">{_("改停线")}</button></div></div><h3>{_("额度分给谁")}</h3>'
            + (f'<div class="card"><table>{rows}</table></div>' if rows else f'<div class="card">{_("没有项目开着「自动跑」，公司现在不会自己花额度。")}<div class="btns" style="margin-top:10px"><button type="button" data-go="projects">{_("去挑项目")}</button></div></div>'))


def spots(s, name, at=None, small=False):
    """能挂的地方：全公司、部门，再是项目。点了就进答复。"""
    here = [("partner", _("全公司"))] + [(d["id"], d["name"]) for d in depts(s)]
    if not small:
        here += [(p["id"], p["name"]) for p in s["projects"].values() if p["state"] not in ("done", "paused", "archived")]
    return "".join(say(f"K+{name}@{i}", _("skill {} 用到「{}」", name, n), n) for i, n in here if not (at or {}).get(i))


def off_btn(s, k, i, label):
    return say(f"K-{k['id']}@{i}", _("「{}」不再用 skill {}", co.spot_name(s, i), k["id"]), label, "chip")


def skill_box(s, p):
    """项目页里：做它要用的 skill。"""
    ks = co.skills_for(s, p["id"])
    more = "".join(say(f"K+{k['id']}@{p['id']}", _("skill {} 用到「{}」", k["id"], p["name"]), k["id"]) for k in s["skills"].values() if k["on"] and k not in ks)
    if not ks and not more:
        return ""
    have = co.installed(s)
    rows = "".join(f'<div class="li"><div class="m"><b>{E(k["id"])}</b><div class="small">{E(k["what"]) if k["id"] in have else _("这台电脑上找不到它了")}</div></div><div class="btns">{off_btn(s, k, p["id"], _("这个项目不用"))}</div></div>' for k in ks)
    return (f'<div class="hd"><h2>{_("做它要用的 skill")}</h2><a class="small" href="#skills">{_("全部插件")}</a></div>{rows}'
            + (f'<details class="more"><summary>{_("再加一个")}</summary><div class="btns">{more}</div></details>' if more else ""))


def skills(s):
    """插件页：公司会用哪些 skill，挂在哪，能换能停。"""
    have, out = co.installed(s), ""
    for k in sorted(s["skills"].values(), key=lambda k: (not k["on"], -k["n"])):
        use, no = [i for i, v in k["at"].items() if v and i in s["org"]], [co.spot_name(s, i) for i, v in k["at"].items() if not v and i in s["org"]]
        chips = "".join(off_btn(s, k, i, co.spot_name(s, i) + " ×") for i in use) or f'<span class="small">{up(_("现在没用在哪"))}</span>'
        n = sum(1 for p in s["projects"].values() if p["state"] not in ("done", "paused", "archived") and k in co.skills_for(s, p["id"]))
        tell = [_("{} 个项目带着它", n)] + ([_("派过 {} 次活", k["n"])] if k["n"] else []) + ([_("{}除外", _("、").join(no))] if no else [])
        turn = say(f"K0:{k['id']}", _("全部停用 skill {}", k["id"]), _("全部停用")) if k["on"] else say(f"K1:{k['id']}", _("启用 skill {}", k["id"]), _("启用"))
        out += (f'<div class="card sk{"" if k["on"] else " no"}"><div class="hd"><h2>{E(k["id"])}</h2><div class="btns">{turn}</div></div>'
                f'<div>{E(k["what"]) if k["id"] in have else _("这台电脑上找不到它了，派活时会跳过")}</div>'
                + (f'<div class="chips">{chips}</div><div class="small">{E(up(_("，").join(tell)))}</div><details class="more"><summary>{_("用到别处")}</summary><div class="btns">{spots(s, k["id"], k["at"])}</div></details>' if k["on"] else f'<div class="small">{_("停用中。挂在哪都还记着，启用就恢复")}</div>') + "</div>")
    rest = "".join(f'<details class="li"><summary><b>{E(n)}</b><span class="small clip">{E(d)}</span></summary><div class="btns">{spots(s, n, small=True)}</div></details>' for n, (d, f) in have.items() if n not in s["skills"])
    return (f'<p class="lead">{_("挂在部门上，部门里的项目都会带着它，以后新立的项目也自动带上。派活时会写进简报。")}</p>'
            + (f'<div class="sks">{out}</div>' if out else f'<div class="card">{_("还没有挂上 skill。从下面挑一个，点开选用在哪。")}</div>')
            + (f'<h3>{_("这台电脑上装着、还没用上的")}</h3>{rest}' if rest else ""))


def rule_card(s, r, record):
    """一条规则：怎么做、反例正例、说过几次、原话在哪说的。"""
    one = rulebook.about(r)
    kinds = "".join(f'<span class="kd">{E(k)}</span>' for k in r["kinds"] or ([] if one and r["state"] in ("on", "try") else [rulebook.ABOUT[one] if one else _("所有成品")])) + (f'<span class="kd">{rulebook.STATES["try"]}</span>' if one in ("run", "all") and r["state"] == "try" else "")
    eg = "".join(f'<div class="eg {c}"><b>{t}</b><span>{E(x)}</span></div>' for c, t, x in (("no", _("反例"), r["bad"]), ("ok", _("正例"), r["good"])) if x)
    def spoke(x):
        if u := chat_url(x["src"]) if x["src"] and record(x["src"]) else "":
            return _("，") + f'<a href="{E(u)}">{_("去那个对话")}</a>'
        return _("，") + E(_("看板上说的") if x["src"][1:].isdigit() else co.short(x["src"], 60)) if x["src"] else ""
    said = "".join(f'<div class="q">{E(x["q"])}<small>{E(x["t"][5:10])}{spoke(x)}</small></div>' for x in reversed(r["said"]))
    seen = [s["projects"][i] for i in r.get("from", []) if i in s["projects"] and s["projects"][i]["share"]]
    said += f'<div class="q">{E(_("、").join(x["name"] for x in seen))}<small>{_("从这些项目看出来的")}</small></div>' if seen else ""
    say_n = _("；").join(([_("你提过 {} 次", len(r["said"]))] if r["said"] else []) + ([_("依据 {} 个项目", len(seen))] if seen else []) + ([_("核对时发现 {} 次未遵守", r["missed"])] if r.get("missed") else []))
    data = {k: r[k] for k in ("text", "bad", "good", "at")} | {"kinds": _("、").join(r["kinds"]), "about": one}
    edit = f'<button type="button" data-re="{E(r["id"])}" data-j="{E(json.dumps(data, ensure_ascii=False))}">{_("修改")}</button>'
    use, stop = say(f"Ron:{r['id']}@{co.stamp(r)}", _("采用规则 {}", r["id"]), _("采用") if r["state"] != "off" else _("重新启用")), say(f"Roff:{r['id']}", _("停用规则 {}", r["id"]), _("停用"))
    btns = {"on": edit + stop, "new": use + edit + stop, "try": ("" if one == "pick" else use) + edit + stop, "off": use}[r["state"]]
    kinds = kinds and f'<div class="kds">{kinds}</div>'
    return (f'<article class="card rl {r["state"]}" id="r-{E(r["id"])}">{kinds}<p class="rt">{E(r["text"])}</p>{eg}'
            + (shots({"show": r["show"], "options": [], "id": r["id"]}, [])[0] if r.get("show") else "")
            + f'<details class="more"><summary>{E(say_n)}</summary>{said}</details><div class="btns">{btns}</div></article>')


def rules(s):
    """记忆页：上面是总览，每个部门一格，一个点是一条规则；下面是选中部门的规则，用户能看、能改、能停。"""
    record = functools.lru_cache(None)(co.words.record)  # 一个对话只找一次
    rs = co.living(s)
    home_ = lambda r: "partner" if r["at"] == "partner" else co.dept_of(s, r["at"])
    tabs = [("partner", _("全公司"))] + [(d["id"], d["name"]) for d in depts(s)]
    week = co.ts(co.now() - co.dt.timedelta(days=7))
    new = sorted(((r["said"][-1]["t"], r) for r in rs if r["state"] in ("on", "try") and r["said"] and r["said"][-1]["t"] > week), key=lambda x: x[0], reverse=True)[:4]
    count = lambda r: _("第 {} 次提到", len(r["said"])) if len(r["said"]) > 1 else _("第一次提到")
    fresh = "".join(f'<button type="button" data-rd="{E(home_(r))}" data-rr="{E(r["id"])}"><b>{E(r["text"])}</b><span class="small">{E(_("，").join([dict(tabs).get(home_(r), ""), count(r), t[5:10]]))}</span></button>' for t, r in new)
    alive = ("on", "try", "new")
    def cell(i, name):
        """总览里的一格：每类成品一行，一个点是一条规则。"""
        mine = sorted((r for r in rs if home_(r) == i and r["state"] in alive), key=lambda r: (alive.index(r["state"]), r["id"]))
        by, order = {}, [x for _k, x in rulebook.ABOUT.items()] if i == "partner" else []
        for r in mine:
            for k in r["kinds"] or [rulebook.ABOUT[rulebook.about(r)] if i == "partner" else _("所有成品")]:
                by.setdefault(k, []).append(r)
        rows = "".join(f'<span class="mk"><span>{E(k)}</span><span class="ds">' + "".join(f'<i class="{r["state"]}" title="{E(r["text"])}"></i>' for r in xs) + "</span></span>" for k, xs in sorted(by.items(), key=lambda x: order.index(x[0]) if x[0] in order else -len(x[1])))
        return len(mine), f'<button type="button" data-rd="{E(i)}" data-n="{len(mine)}" aria-pressed="false"><b>{E(name)}<em>{len(mine) or ""}</em></b>{rows or "<span class=small>" + _("还没有") + "</span>"}</button>'
    first, *others = [cell(i, name) for i, name in tabs]
    out = (f'<p class="lead">{_("各部门从你的意见中归纳出你的风格取舍，供部门内的所有项目参考，交付前逐条核对。全公司只记各部门都适用的经验，例如你偏好哪类项目。只涉及单个项目的要求不记在这里。")}</p>'
           + f'<div class="hd first"><h2>{_("按部门查看")}</h2><button type="button" id="rnew">{_("新增规则")}</button></div><div class="lg">' + "".join(f'<span><i class="{x}"></i>{rulebook.STATES[x]}</span>' for x in alive) + "</div>"
           + f'<div class="mm" id="rds" role="group" aria-label="{_("选择部门")}">' + "".join(x[1] for x in [first, *sorted(others, key=lambda x: -x[0])]) + "</div>")
    for i, name in tabs:
        mine, body = [r for r in rs if home_(r) == i], f'<h2 class="rh">{E(name)}</h2>'
        groups = [("new", rulebook.STATES["new"], _("从以往的资料中整理，采用后才开始执行"), lambda r: r["state"] == "new")]
        if i == "partner":  # 全公司的按三种经验分
            tells = {"pick": _("推荐新项目和立项时参考"), "run": _("项目负责人安排工作时照着办"), "all": _("写入所有任务的简报，验收时逐条核对")}
            groups += [(k, x, tells[k], lambda r, k=k: r["state"] in ("on", "try") and rulebook.about(r) == k) for k, x in rulebook.ABOUT.items()]
        else:
            groups += [("on", rulebook.STATES["on"], _("写入任务简报，验收时逐条核对"), lambda r: r["state"] == "on"), ("try", rulebook.STATES["try"], _("你只提过一次，先作参考；再提一次即必须遵守"), lambda r: r["state"] == "try")]
        for st, head, tell, fit in groups:
            if xs := sorted((r for r in mine if fit(r)), key=lambda r: (r["state"] == "try", r["kinds"], list(rulebook.ABOUT).index(rulebook.about(r) or "all"), r["id"])):
                every = f'<div class="btns">{say(f"Rpass:{i}@{len(co.shown(s, i))}", _("采用「{}」等着过目的 {} 条规则", name, len(xs)), _("全部采用"))}</div>' if st == "new" else ""
                body += f'<div class="hd"><div><h3>{head}<i>{len(xs)}</i></h3><span class="small">{tell}</span></div>{every}</div><div class="rls">{"".join(rule_card(s, r, record) for r in xs)}</div>'
        body += "" if any(r["state"] in alive for r in mine) else f'<div class="card">{_("还没有规则。你对成品提出的意见会整理到这里，你也可以自己新增。")}</div>'
        if go := [k.split("|", 1)[1] for k, v in s["trust"].items() if v["on"] and k.split("|", 1)[0] == i]:
            body += f'<div class="hd"><div><h3>{_("已改由审查员验收的")}</h3><span class="small">{_("由另一个 AI 按规则核对，不再请你逐件确认。点击某一类，即可恢复为先由你确认")}</span></div></div><div class="chips">' + "".join(say(f"Rask:{i}|{k}", _("「{}」恢复为先由我确认", k), k + " ×", "chip") for k in go) + "</div>"
        if off := [r for r in mine if r["state"] == "off" and not r.get("into")]:
            body += f'<details class="more"><summary>{_("停用的 {} 条", len(off))}</summary><div class="rls">{"".join(rule_card(s, r, record) for r in off)}</div></details>'
        out += f'<div class="rd" data-d="{E(i)}" hidden>{body}</div>'
    return out + (f'<div class="hd"><h2>{_("最近学到的")}</h2></div><div class="card nr">{fresh}</div>' if fresh else "")


def rule_box(s):
    """改一条规则、加一条规则的弹窗。"""
    spots_ = [("partner", _("全公司"))] + [(d["id"], d["name"]) for d in depts(s)]
    line = lambda i, t, hint: f'<label for="{i}">{t}</label><input id="{i}" maxlength="{co.room(120)}" placeholder="{E(hint)}">'
    return (f'<dialog class="addb" id="rub" aria-labelledby="ruh"><form><h2 id="ruh"></h2><div id="ruw"><label for="rua">{_("适用范围")}</label><select id="rua">' + "".join(f'<option value="{E(i)}">{E(n)}</option>' for i, n in spots_) + "</select></div>"
            + f'<div id="ruq"><label for="rut2">{_("类型")}</label><select id="rut2">' + "".join(f'<option value="{k}">{x}</option>' for k, x in rulebook.ABOUT.items()) + "</select></div>"
            + f'<label for="rut">{_("规则")}</label><textarea id="rut" rows="3" maxlength="{co.room(120)}"></textarea>'
            + '<div id="rukw">' + line("ruk", _("适用的成品"), _("例如：视频字幕、封面。不填则适用于所有成品")) + f'</div>' + line("rub1", _("反例"), _("选填")) + line("rug", _("正例"), _("选填"))
            + f'<p class="small" id="rus"></p><p class="err" id="rue" role="alert" hidden></p><div class="btns"><button type="button" id="run">{_("取消")}</button><button type="submit" class="pri" id="ruy">{_("保存")}</button></div></form></dialog>')


def records(s, ev):
    st = lambda x: _("用完作废") if not x["left"] else _("过期作废") if co.now() > co.parse_ts(x["until"]) else _("还没用")
    g = sorted(s["grants"].values(), key=lambda x: x["id"], reverse=True)[:12]
    a = "".join(f'<tr><td class="d">{E(x["t"][5:])}</td><td>{E(x["site"])}{_("，")}{E(_("、").join(co.ONCE[k] for k in x["kinds"]))}<div class="small">{_("你说的：")}{E(x["quote"])}</div></td><td class="d">{st(x)}</td></tr>' for x in g)
    b = "".join(f'<tr><td>{E(x["site"])}</td><td class="small">{_("你说的：")}{E(x["quote"])}</td></tr>' for x in s["sites"].values())
    r = "".join(f'<tr><td class="d">{E(e["t"][5:])}</td><td>{E(e["what"])}</td></tr>' for e in [e for e in ev if e.get("show") and "」验收：通过" not in e["what"]][:30])
    done = sorted((t for t in s["tasks"].values() if t["state"] == "done" and not t.get("plan")), key=lambda t: t.get("finished", ""), reverse=True)[:8]
    fin = "".join(f'<tr><td class="d">{E(t.get("finished", "")[5:])}</td><td>{E(t["title"])}<div class="small">{E(t.get("evidence", ""))}</div></td><td class="d">{link(t.get("source"), _("看结果"))}</td></tr>' for t in done)
    no = lambda x: f"<tr><td>{x}</td></tr>"
    return ((f'<h3 style="margin-top:0">{_("最近做完")}</h3><div class="card"><table>{fin}</table></div>' if fin else "")
            + f'<h3{"" if fin else " style=margin-top:0"}>{_("公司做了什么")}</h3><div class="card"><table>{r or no(_("还没有"))}</table></div>'
            f'<h3>{_("你给过的授权")}</h3><div class="two"><div class="card"><div class="lab">{_("填个人信息，用一次就作废")}</div><table>{a or no(_("没有给过"))}</table></div>'
            f'<div class="card"><div class="lab">{_("可以直接用的已登录网站")}</div><table>{b or no(_("没有给过"))}</table></div></div>')


JS = r"""
const $=(q,r=document)=>r.querySelector(q),$$=(q,r=document)=>[...r.querySelectorAll(q)],root=document.documentElement;
const mem={get(k){try{return JSON.parse(sessionStorage.getItem('co.'+k))}catch(e){return null}},set(k,v){try{sessionStorage.setItem('co.'+k,JSON.stringify(v))}catch(e){}}};
const press=(b,v)=>b.setAttribute('aria-pressed',!!v),on=b=>b.getAttribute('aria-pressed')==='true';
root.classList.add('js');
// 图载不出来：图标换成首字，封面露出垫在下面的颜色和字
const lost=i=>{const b=i.parentNode;if(b?.classList.contains('pi')){b.classList.remove('im');b.textContent=b.dataset.m}else i.remove()};
document.addEventListener('error',e=>{if(e.target.tagName==='IMG')lost(e.target)},true);$$('img').forEach(i=>{if(i.complete&&!i.naturalWidth)lost(i)});
// APP 有值：开在看板 app 里，能直接提交、实时更新。没有值：双击打开的单个文件，只能复制
const APP=$('meta[name=app]').content,RE=mem.get('re')||{},keepers={};mem.set('re',null);if(RE.on){root.classList.add('calm');setTimeout(()=>root.classList.remove('calm'),300)}
const post=async(u,d)=>{const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json','X-Co':APP},body:JSON.stringify(d)});const j=await r.json();if(!r.ok)throw Error(j.msg);return j};
const again=msg=>{const s={on:1,msg,y:$('.main').scrollTop,wy:scrollY};for(const k in keepers)s[k]=keepers[k]();mem.set('re',s);location.reload()};
try{const t=localStorage.getItem('co.theme');if(t)root.dataset.theme=t}catch(e){}
const H=new Date().getHours();$('#hey').textContent=(H<5?'«晚上好»':H<11?'«早上好»':H<13?'«中午好»':H<18?'«下午好»':'«晚上好»')+(ME&&'«，»'+ME);const OLD=$('#hi').textContent;
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';'),chatUrl=s=>!s||s.startsWith('gemini:')?'':s.startsWith('codex:')?'codex://threads/'+encodeURIComponent(s.slice(6)):'claude://claude.ai/epitaxy/'+encodeURIComponent(s),still=matchMedia('(prefers-reduced-motion:reduce)').matches;
// 这一摊归哪家 AI：点了就换
const whose=id=>{const n=ORG[id];return n?.to?`<details class="more"><summary>«谁来做：»${esc(AIS[n.k])}</summary><div class="btns">${Object.entries(AIS).filter(([k])=>k!==n.k).map(([k,v])=>`<button type="button" aria-pressed="false" data-k="H-${esc(id)}" data-say="«「${esc(n.n)}」交给 ${v}»">«交给 ${v}»</button>`).join('')}</div><div class="note">«整组的活、验收和额度都换到那一家，账本和看板不变»</div></details>`:''};
const ico=(d,n)=>`<span class="ico" style="--h:${HUE[d]||(d==='boss'?'linear-gradient(135deg,#ff9a2e,#f0561f)':'#5b5a68')}">${d==='boss'?ICON.user:ICON[d]||esc((n||'')[0])}</span>`;
// 换页，每页有自己的网址
let cur='home',at='';
// 置顶的项目和侧边栏宽窄只记在这台电脑上
const kept={get(k,d){try{return JSON.parse(localStorage.getItem('co.'+k))??d}catch(e){return d}},set(k,v){try{localStorage.setItem('co.'+k,JSON.stringify(v))}catch(e){}}};
let pins=kept.get('pins',[]);
function pinned(){pins=pins.filter(k=>PROJ[k]);document.body.classList.toggle('haspin',!!pins.length);
 $('#pins').innerHTML=pins.map(k=>{const p=PROJ[k],c={you:'amber',bad:'red'}[p.g];return `<div class="ri pin"><a href="#p/${encodeURIComponent(k)}" aria-current="${k===at}" aria-label="${esc(p.n)}${c?`«，»${esc(p.gn)}`:''}"><span class="ch">${p.ic}${c?`<i class="dot ${c}"></i>`:''}</span><span class="tx">${esc(p.n)}</span></a><button type="button" class="un" data-pin="${esc(k)}" aria-label="«取消置顶 ${esc(p.n)}»" title="«取消置顶»">${ICON.un}</button></div>`}).join('');
 $$('.rail [data-go]').forEach(b=>b.setAttribute('aria-current',b.dataset.go===(cur==='p'?pins.includes(at)?'':'projects':cur)));
 $$('.pinb').forEach(b=>{const o=pins.includes(b.dataset.pin);press(b,o);b.title=o?'«取消置顶»':'«置顶»'});
 const b=$('#pinit'),o=pins.includes(at);b.hidden=!at;b.dataset.pin=at;press(b,o);$('span',b).textContent=o?'«已置顶»':'«置顶»'}
document.addEventListener('click',e=>{const b=e.target.closest('[data-pin]');if(!b)return;const k=b.dataset.pin;pins=pins.includes(k)?pins.filter(x=>x!==k):[...pins,k];kept.set('pins',pins);pinned()});
const wide=v=>{root.classList.toggle('wide',v);const b=$('#fix');press(b,v);$('.tx',b).textContent=v?'«收起侧边栏»':'«展开侧边栏»';b.setAttribute('aria-label',$('.tx',b).textContent);nm.hidden=true;draw()};
// 收起时指着图标，旁边冒出名字
const nm=document.body.appendChild(Object.assign(document.createElement('div'),{className:'nm',hidden:true}));
const named=e=>{const b=e.target.closest?.('.rail .ri');if(!b||root.classList.contains('wide')||innerWidth<=900||e.type==='focusin'&&!e.target.matches(':focus-visible')){nm.hidden=true;return}const r=b.getBoundingClientRect();nm.textContent=$('.tx',b).textContent;nm.hidden=false;nm.style.left=r.right+12+'px';nm.style.top=r.top+r.height/2+'px'};
['pointerover','focusin'].forEach(k=>document.addEventListener(k,named));document.addEventListener('pointerleave',()=>{nm.hidden=true});$('.rp').addEventListener('scroll',()=>{nm.hidden=true});
$('#fix').onclick=()=>{const v=!root.classList.contains('wide');kept.set('wide',v);wide(v)};
function route(keep){const [a,id,tab]=(decodeURIComponent(location.hash.slice(1))||'home').split('/');cur=a==='p'&&PROJ[id]?'p':TITLES[a]?a:'home';
 $$('.view').forEach(x=>x.classList.toggle('on',x.id==='v-'+cur));at=cur==='p'?id:'';pinned();
 pop.hidden=true;
 if(cur==='p'){project(id,tab||'home');requestAnimationFrame(()=>packs())}else{$('#hi').textContent=OLD;$('#title').textContent=TITLES[cur];$('#tic').innerHTML=''}
 document.body.dataset.at=cur;mem.set('at',location.hash);if(keep!==true){$('.main').scrollTop=0;if(innerWidth<900)scrollTo(0,0)}if(cur==='people'&&!$('#tree').firstChild)Tree($('#tree'),'partner');draw();show()}
const go=v=>{location.hash=v};addEventListener('hashchange',route);
document.addEventListener('click',e=>{const b=e.target.closest('[data-go],[data-say],.sw,[data-only]');if(!b)return;
 if(b.dataset.go)go(b.dataset.go);else if(b.dataset.say)put(b.dataset.k,b.dataset.say);else if(b.dataset.only)only(b.dataset.only);else put(b.dataset.k,b.dataset.now==='true'?b.dataset.off:b.dataset.on)});

// 人事树：点节点展开，镜头推过去
function Tree(box,rootId){const kids={},DX=262,DY=62,NW=206,NH=52;Object.entries(ORG).forEach(([k,n])=>{if(n.p)(kids[n.p]??=[]).push(k)});
 const rank=k=>(ORG[k].s?0:2)+((kids[k]||[]).length?0:1);Object.values(kids).forEach(a=>a.sort((x,y)=>(x==='x')-(y==='x')||(ORG[x].l==='dept'?0:rank(x)-rank(y))));
 const was=RE.tree?.root===rootId&&ORG[RE.tree.sel]?RE.tree:null;RE.tree=null;keepers.tree=()=>({root:rootId,open:[...open],sel,cam});
 const open=new Set((was?.open||[rootId]).filter(k=>ORG[k])),els={},cam={x:0,y:0,k:1};let sel=was?.sel||rootId,raf=0,late=0,tgt={},ct={...cam};
 box.innerHTML='<div class="wd"><svg class="ln"></svg></div><div class="tb"><button type="button" data-t="fit">«恢复视角»</button><button type="button" data-t="fold"></button></div><div class="wh"></div>';
 const wd=$('.wd',box),ln=$('.ln',box),wh=$('.wh',box),up=k=>{const a=[];for(let p=ORG[k].p;p&&k!==rootId;p=ORG[p].p){a.push(p);if(p===rootId)break}return a};
 function layout(){tgt={};let row=0;(function walk(k,d){const c=open.has(k)?kids[k]||[]:[];if(!c.length){tgt[k]={x:d*DX,y:row++*DY,o:1};return}c.forEach(x=>walk(x,d+1));tgt[k]={x:d*DX,y:(tgt[c[0]].y+tgt[c[Math.min(c.length,8)-1]].y)/2,o:1}})(rootId,0)}
 function aim(ks,all){const W=box.clientWidth,H=box.clientHeight-(wh.offsetHeight+26),xs=ks.map(k=>tgt[k].x),ys=ks.map(k=>tgt[k].y),x0=Math.min(...xs),x1=Math.max(...xs)+NW,y0=Math.min(...ys),y1=Math.max(...ys)+NH,
  fit=Math.min(1.08,(W-48)/(x1-x0),(H-90)/(y1-y0)),k=all?Math.max(.2,fit):Math.max(.84,fit);let y=H/2+20-(y0+y1)/2*k;if((y1-y0)*k>H-60)y=62-y0*k;ct={k,x:W/2-(x0+x1)/2*k,y};if((x1-x0)*k>W-30)ct.x=W-20-x1*k;return fit}
 const focus=()=>{const c=open.has(sel)?kids[sel]||[]:[],p=ORG[sel].p;if(!(sel!==rootId&&tgt[p]&&aim([sel,...c,p])>=.84))aim([sel,...c])};
 // 恢复视角：整棵树放得下又看得清就放整棵；不然回到拖动之前的样子：选中的那块，选着最上面时从头看起
 const back=()=>{if(aim(Object.keys(tgt),1)<.84)sel===rootId?aim(Object.keys(tgt)):focus()};
 const bosses=[];(function walk(k){if(kids[k]){bosses.push(k);kids[k].forEach(walk)}})(rootId);const folded=()=>!bosses.some(k=>k!==rootId&&open.has(k)),fold=$('[data-t=fold]',box);fold.hidden=bosses.length<2;
 function node(k){const n=ORG[k],c=(kids[k]||[]).length,b=document.createElement('button');b.type='button';b.className='nd';b.innerHTML=(PROJ[k]?.ic||ico(n.l==='partner'?'boss':n.d,n.n))+`<span><b>${esc(n.n)}</b><small>${esc(n.r)}</small></span>`+(c?`<em>${c}</em>`:'');b.title=n.n;
  b.onclick=()=>{if(drag>6)return;if(c){if(open.has(k)&&(sel===k||k===rootId&&sel===k)){(function shut(x){open.delete(x);(kids[x]||[]).forEach(shut)})(k)}else{(kids[n.p]||[]).forEach(function shut(x){if(x!==k){open.delete(x);(kids[x]||[]).forEach(shut)}});open.add(k)}}sel=k;paint(focus)};wd.append(b);return b}
 function paint(cam0){layout();
  for(const k in tgt)if(!els[k]){const p=ORG[k].p,s=els[p]?.c||tgt[p]||tgt[k];els[k]={b:node(k),c:{x:s.x,y:s.y,o:0},l:p&&k!==rootId?ln.appendChild(document.createElementNS('http://www.w3.org/2000/svg','path')):null}}
  const hot=new Set([sel,...up(sel),...(open.has(sel)?kids[sel]||[]:[])]);info();fold.textContent=folded()?'«全部展开»':'«全部收起»';
  for(const k in els){const e=els[k],n=ORG[k];e.b.classList.toggle('sel',k===sel);if((kids[k]||[]).length)e.b.setAttribute('aria-expanded',open.has(k));e.t=tgt[k]?{...tgt[k],o:hot.has(k)||sel===rootId?1:.45}:{...(tgt[n.p]||e.c),o:0};if(e.l)e.l.classList.toggle('hot',hot.has(k)&&sel!==rootId)}
  cam0();run()}
 function put1(){wd.style.transform=`translate(${cam.x}px,${cam.y}px) scale(${cam.k})`;for(const k in els){const e=els[k],c=e.c;e.b.style.transform=`translate(${c.x}px,${c.y}px)`;e.b.style.opacity=c.o;if(e.l){const p=els[ORG[k].p]?.c||c,x=p.x+NW,y=p.y+NH/2,Y=c.y+NH/2,m=(c.x-x)/2;e.l.setAttribute('d',`M${x},${y}C${x+m},${y} ${c.x-m},${Y} ${c.x},${Y}`);e.l.style.opacity=c.o}}}
 function run(){cancelAnimationFrame(raf);clearTimeout(late);const from={...cam},a=Object.fromEntries(Object.entries(els).map(([k,e])=>[k,{...e.c}])),t0=performance.now(),D=still||document.hidden?0:460;
  const end=()=>{for(const k in els)if(!tgt[k]){els[k].b.remove();els[k].l?.remove();delete els[k]}put1()},mix=(o,f,t,p)=>{for(const q in t)o[q]=f[q]+(t[q]-f[q])*p};
  const step=now=>{const r=D?Math.min(1,(now-t0)/D):1,p=1-Math.pow(1-r,3);mix(cam,from,ct,p);for(const k in els)if(els[k].t&&a[k])mix(els[k].c,a[k],els[k].t,p);put1();if(r<1)raf=requestAnimationFrame(step);else{clearTimeout(late);end()}};if(D){raf=requestAnimationFrame(step);late=setTimeout(()=>{cancelAnimationFrame(raf);step(t0+D)},D+90)}else step(t0)}
 function info(){const n=ORG[sel],P=PROJ[sel],b=ORG[n.p];wh.innerHTML=`<div><b>${esc(n.n)}</b> <span class="small">${esc(n.r)}${b&&n.p!=='partner'&&n.l!=='x'?`«，归 ${esc(b.n)} 管»`:''}</span><div class="small">${esc(P?P.why:n.b||(n.s?'':'«没有专人对话，有事找合伙人»'))}</div></div><div class="btns">${P&&cur!=='p'?`<a href="#p/${encodeURIComponent(sel)}">«看项目»</a>`:''}${chatUrl(n.s)?`<a href="${chatUrl(n.s)}">«去对话»</a>`:''}</div>${n.h?.length?`<details class="more" style="flex:1 0 100%"><summary>«顾问» ${n.h.length}</summary><div class="btns" style="max-height:24vh;overflow:auto">${n.h.map(([t,i])=>chatUrl(i)?`<a href="${chatUrl(i)}">${esc(t)}</a>`:`<span>${esc(t)}</span>`).join('')}</div></details>`:''}${n.l==='dept'?`<div style="flex:1 0 100%">${whose(sel)}</div>`:''}`;show()}
 let drag=0,from=null;box.onpointerdown=e=>{if(e.target.closest('.wh,.tb'))return;drag=0;from={x:e.clientX,y:e.clientY,cx:cam.x,cy:cam.y}};
 box.onpointermove=e=>{if(!from)return;const dx=e.clientX-from.x,dy=e.clientY-from.y;drag=Math.max(drag,Math.hypot(dx,dy));if(drag>6){cancelAnimationFrame(raf);clearTimeout(late);for(const k in els)if(els[k].t)els[k].c={...els[k].t};cam.x=from.cx+dx;cam.y=from.cy+dy;ct={...cam};put1()}};
 addEventListener('pointerup',()=>{from=null});
 box.addEventListener('wheel',e=>{e.preventDefault();cancelAnimationFrame(raf);clearTimeout(late);for(const k in els)if(els[k].t)els[k].c={...els[k].t};if(e.ctrlKey||e.metaKey){const r=box.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,k=Math.max(.35,Math.min(1.8,cam.k*Math.exp(-e.deltaY*.006)));cam.x=x-(x-cam.x)*k/cam.k;cam.y=y-(y-cam.y)*k/cam.k;cam.k=k}else{cam.x-=e.deltaX;cam.y-=e.deltaY}ct={...cam};put1()},{passive:false});
 $('[data-t=fit]',box).onclick=()=>{layout();back();run()};fold.onclick=()=>{const all=folded();open.clear();(all?bosses:[rootId]).forEach(k=>open.add(k));sel=rootId;paint(all?back:focus)};
 paint(()=>{if(was){Object.assign(cam,was.cam);ct={...cam};return}focus();Object.assign(cam,ct,{k:ct.k*.9})})}

// 项目详情
const SN={todo:'«还没做»',doing:'«正在做»',wait:'«等你确认»',done:'«做完了»',skip:'«不用做»',block:'«卡住了»','?':'«待核实»'},DONE=x=>x.s==='done'||x.s==='skip';
function project(id,tab){const p=PROJ[id],mates=Object.values(ORG).filter(n=>n.p===id).length,past=p.flow.flatMap(f=>f.steps).filter(x=>x.s==='done'&&x.t).sort((a,b)=>b.t.localeCompare(a.t)),
  tabs={home:'«总览»',flow:'«进度»',team:'«人事»',...(p.fb.length?{fb:'«反馈»'}:{}),...(past.length?{log:'«做过什么»'}:{})},h=t=>'#p/'+encodeURIComponent(id)+(t==='home'?'':'/'+t);if(!tabs[tab])tab='home';
 $('#hi').textContent=p.dn;$('#title').textContent=p.n;$('#tic').innerHTML=p.ic;
 $('#pm').innerHTML=`<a class="back" href="#projects">← «全部项目»</a>${p.cv}<nav class="menu">${Object.entries(tabs).map(([k,v])=>`<a href="${h(k)}" aria-current="${k===tab}">${v}${k==='fb'?`<span>${p.fb.length}</span>`:k==='team'&&mates?`<span>${mates}</span>`:''}</a>`).join('')}</nav><hr>`
  +(p.g==='off'?'':`<button type="button" class="sw" role="switch" data-now="${p.auto}" data-k="P-${esc(id)}" data-on="«「${esc(p.n)}」打开自动运行»" data-off="«「${esc(p.n)}」关掉自动运行»"><i></i>«自动跑»</button><div class="note">«开着就自己往下做，等你定、额度用完时才停»</div>`)
  +(chatUrl(p.s)?`<div class="btns" style="margin-top:16px"><a href="${chatUrl(p.s)}">«和负责人聊»</a></div>`:'')+(p.g==='off'?'':whose(id));
 const v=$('#v-p'),pct=p.pct,strip=p.flow.length>1?`<div class="hd"><h2>«走到哪了»</h2><a class="small" href="${h('flow')}">«看每一步»</a></div><div class="strip">${p.flow.map((f,i)=>{const n=f.steps.filter(DONE).length;return`<a href="${h('flow')}" class="${i===curPhase(p)?'cur':''}"><b title="${esc(f.name)}">${esc(f.name)}</b><span class="small">${n===f.steps.length?'«做完了»':n+'/'+f.steps.length}</span><div class="bar"><i style="width:${n/f.steps.length*100}%"></i></div></a>`}).join('')}</div>`:'';
 const p0=p.fb.filter(b=>b.sev==='P0');
 if(tab==='home')v.innerHTML=`<div class="hero ask g${{you:2,bad:2,go:0,live:0}[p.g]??1}"><div class="t"><div><h2>${esc(p.why)}</h2>${p.next&&p.next!==p.why?`<small>«接下来：»${esc(p.next)}</small>`:''}</div></div>${pct==null?'':`<div><div class="bar"><i style="width:${pct}%"></i></div><small style="display:block;margin-top:6px">«这一版走了 ${Math.round(pct)}%»</small></div>`}</div>`
   +(p.asks?`<div class="hd"><h2>«等你处理»</h2></div><div class="feat">${p.asks}</div>`:'')+(p.told?`<div class="hd"><h2>«你答复过的»</h2></div><div class="feat">${p.told}</div>`:'')+(p0.length?`<div class="hd"><h2>«要先修的»</h2><a class="small" href="${h('fb')}">«全部反馈»</a></div>${p0.map(fbRow).join('')}`:'')+strip
   +p.skills+(p.goal||p.note?`<div class="hd"><h2>«要记得的»</h2></div><div class="card">${[p.goal,p.note].filter(Boolean).map(x=>`<div>${esc(x)}</div>`).join('')}</div>`:'');
 else if(tab==='flow'){v.innerHTML='<div></div>'+(p.ops.length?`<div class="hd"><h2>«上线以后一直要管的»</h2></div><div class="strip">${p.ops.map(o=>`<a href="${h(/bug|建议/.test(o[0])&&p.fb.length?'fb':'flow')}"><b>${esc(o[0])}</b><span class="st"><i class="dot ${o[1]==='bad'?'red':'amber'}"></i>${esc(o[2])}</span></a>`).join('')}</div>`:'');Flow(v.firstChild,id,p)}
 else if(tab==='team'){v.innerHTML='<div class="tr in"></div>'+(mates?'':'<p class="small">«这个项目现在由负责人一个人做，活多了再加人。»</p>');Tree(v.firstChild,ORG[id]?id:'partner')}
 else if(tab==='fb')v.innerHTML=[['«严重，要先修»',b=>b.sev==='P0'],['«其他问题»',b=>b.bug&&b.sev!=='P0'],['«建议»',b=>!b.bug]].map(([n,f])=>{const a=p.fb.filter(f);return a.length?`<h3>${n} ${a.length}</h3>${a.map(fbRow).join('')}`:''}).join('');
 else v.innerHTML=`<div class="card"><table>${past.map(x=>`<tr><td class="d">${esc(x.t.slice(5,10))}</td><td><b style="font-weight:600">${esc(x.l)}</b>${x.note?`<div class="small">${esc(x.note)}</div>`:''}</td></tr>`).join('')}</table></div>`}
const sayBtns=(id,p)=>`<div class="btns" style="margin-top:12px">${['«可以，往下走»','«要改»'].map(x=>`<button type="button" data-k="S-${esc(id)}" data-say="${esc(p.head+'«：»'+x)}">${x}</button>`).join('')}</div><input class="why" data-w="S-${esc(id)}" data-q="${esc(p.head)}" maxlength="200" autocomplete="off">`;
const fbRow=b=>`<details class="li" style="display:block"><summary style="cursor:pointer;list-style:none"><span class="clip">${esc(b.text)}</span></summary><div class="small" style="margin-top:6px">«${esc(b.t.slice(5,10))} 收到。»${esc(b.text)}</div></details>`;
const curPhase=p=>{const i=p.flow.findIndex(f=>f.steps.some(x=>!DONE(x)));return i<0?p.flow.length-1:i};
// 进度流程：做完的阶段收起，现在的阶段展开并滚到眼前
let VER={};
function Flow(box,id,p0){const vs=p0.vers,old_=vs.find(x=>x.v===VER[id]&&x!==vs[vs.length-1]),p=old_?{...p0,flow:old_.flow,ver:old_.v,wait:''}:p0;if(!p.flow.length){box.innerHTML=`<div class="card"><p class="say">${esc(p.next||p.why)}</p><div class="small">${p.said?`«${esc(p.said[1])} 你要了一份，合伙人下次醒来会转给负责人。»`:'«这个项目还没有分步计划，只有上面这句进度。»'}</div><div class="btns" style="margin-top:12px"><button type="button" data-k="L-${esc(id)}" data-say="«「${esc(p.n)}」列一份分步计划»">«让负责人列一份»</button></div></div>`;show();return}
 const pick_=()=>{const m=x=>x===vs[vs.length-1]?'«现在这一版»':x.e?`«${x.e.slice(0,10)} 做完»`:x.s?`«${x.s.slice(0,10)} 开始»`:'';return p.ver||vs.length?`<div class="vs"><h2>${old_?'«看的是：»':'«当前版本：»'}</h2><button type="button" data-vs aria-haspopup="true" aria-expanded="false"${vs.length>1?'':' disabled'}>${esc(p.ver||'«未命名»')}${vs.length>1?'<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>':''}</button><div class="vl" hidden>${[...vs].reverse().map(x=>`<button type="button" data-ver="${esc(x.v)}" aria-pressed="${x.v===p.ver}"><b>${esc(x.v||'«未命名»')}</b><span>${esc(x.t||m(x))}</span><small>${x.t?m(x):''}</small></button>`).join('')}</div></div>`:'<h2>«走到哪了»</h2>'};
 const c=curPhase(p),nx=[c,Math.max(0,p.flow[c].steps.findIndex(x=>!DONE(x)))],over=p.flow.every(f=>f.steps.every(DONE)),old=RE.flow?.id===id&&p.flow[RE.flow.sel[0]]?.steps[RE.flow.sel[1]]?RE.flow:null,open=new Set(old?.open||p.flow.map((_,i)=>i).filter(i=>i<=c||p.flow[i].steps.some(x=>x.s!=='todo')));RE.flow=null;let sel=old?.sel||nx,first=true;
 keepers.flow=()=>({id,open:[...open],sel,x:$('.fl',box)?.scrollLeft||0});
 const st=(x,i,j)=>`<button type="button" class="stp ${x.s==='?'?'todo':x.s}${!over&&i===nx[0]&&j===nx[1]?' nx':''}" data-s="${i},${j}" aria-pressed="${sel[0]===i&&sel[1]===j}" style="animation-delay:${j*25}ms"><b>${esc(x.l)}</b><small>${x.s==='done'&&x.t?`«${x.t.slice(5,10)} 做完»`:SN[x.s]||''}</small></button>`,ar='<i class="ar"></i>';
 function steps(f,i){const out=[];let L=null;f.steps.forEach((x,j)=>{if(x.lane==null){L=null;out.push(st(x,i,j))}else{if(!L){L=[];out.push(L)}(L[x.lane]??=[]).push(st(x,i,j))}});return out.map(o=>typeof o==='string'?o:`<div class="par" title="«这几件可以同时做»">${o.filter(Boolean).map(l=>`<div>${ar}${l.join(ar)}</div>`).join('')}</div>`).join(ar)}
 function render(){const keep=$('.fl',box)?.scrollLeft||0,x=p.flow[sel[0]].steps[sel[1]],isWait=x.s==='wait'&&p.wait;
  box.innerHTML=`<div class="hd" style="margin-top:0">${pick_()}<div class="btns">${old_?'<button type="button" data-ver="">«回到现在这一版»</button>':'<button type="button" data-f="now">«回到下一步»</button>'}<button type="button" data-f="all">${open.size===p.flow.length?'«收起»':'«全部展开»'}</button></div></div><div class="fl">${p.flow.map((f,i)=>{const n=f.steps.filter(DONE).length,o=open.has(i);
   return`<section class="ph${i===c&&!over?' cur':''}"><button type="button" data-ph="${i}" aria-expanded="${o}"><b title="${esc(f.name)}">${esc(f.name)}</b><span>${n===f.steps.length?'✓':''} ${n}/${f.steps.length}</span></button><div class="bar"><i style="width:${n/f.steps.length*100}%"></i></div>${o?`<div class="sts">${steps(f,i)}</div>`:`<div class="sq">${f.steps.map(x=>`<i class="${x.s}" title="${esc(x.l)}"></i>`).join('')}</div>`}</section>`}).join(ar)}</div>
   <div class="card"><b style="font-weight:600;font-size:15px">${esc(x.l)}</b> <span class="small">${SN[x.s]||''}${x.who?'«，»'+esc(x.who):''}</span>${x.do?`<div style="margin-top:6px">${esc(x.do)}</div>`:''}${x.note?`<div class="small" style="margin-top:6px">${esc(x.note)}</div>`:''}${isWait?sayBtns(id,p):''}</div>`;
  const fl=$('.fl',box);fl.scrollLeft=keep;if(!first)$$('.stp',box).forEach(b=>b.style.animation='none');show()}
 const look=()=>{const fl=$('.fl',box),b=$('.stp.nx',box)||$('.ph.cur',box);if(b)fl.scrollTo({left:b.getBoundingClientRect().left-fl.getBoundingClientRect().left+fl.scrollLeft-fl.clientWidth/2+b.offsetWidth/2,behavior:first||still?'auto':'smooth'})};
 box.onclick=e=>{const s=e.target.closest('[data-s]'),h=e.target.closest('[data-ph]'),f=e.target.closest('[data-f]'),w=e.target.closest('[data-vs]'),u=e.target.closest('[data-ver]');if(w){const l=$('.vl',box);l.hidden=!l.hidden;w.setAttribute('aria-expanded',!l.hidden)}else if(u){VER[id]=u.dataset.ver;Flow(box,id,p0)}else if(s){sel=s.dataset.s.split(',').map(Number);render()}else if(h){const i=+h.dataset.ph;open.has(i)?open.delete(i):open.add(i);render();if(open.has(i))$$('.ph',box)[i].scrollIntoView({behavior:still?'auto':'smooth',inline:'nearest',block:'nearest'})}
  else if(f?.dataset.f==='now'){open.add(c);sel=nx;render();look()}else if(f){const all=open.size===p.flow.length;open.clear();all?open.add(c):p.flow.forEach((_,i)=>open.add(i));render()}};
 render();if(old)$('.fl',box).scrollLeft=old.x;else look();first=false}
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.vs'))$$('.vl').forEach(l=>{l.hidden=true;l.previousElementSibling.setAttribute('aria-expanded',false)})});
const looks=()=>$$('[data-look]').forEach(b=>press(b,b.dataset.look===(root.dataset.theme||'')));looks();
wide(kept.get('wide',false));
$('#looks').onclick=e=>{const b=e.target.closest('button');if(!b)return;root.dataset.theme=b.dataset.look;try{localStorage.setItem('co.theme',b.dataset.look)}catch(x){}looks();draw()};
$('#langs').onclick=e=>{const b=e.target.closest('button');if(!b||on(b))return;if(APP)post('/do',{lang:b.dataset.say}).then(r=>r.lang.ok?again():note('«没记成»',r.lang.msg)).catch(x=>note('«没提交成»',x.message));else put('lang',b.dataset.say)};
// 筛项目
const q=$('#q'),pop=$('#pop'),F={d:'',g:''};
const unfold=(x,v)=>{x.classList.toggle('shut',!v);$('.fold',x).setAttribute('aria-expanded',v)};
$$('.fold').forEach(b=>b.onclick=()=>{const x=b.parentNode,v=x.classList.contains('shut');x.dataset.open=v?'1':'';unfold(x,v)});
function filter(){const w=q.value.trim().toLowerCase();let all=0;
 $$('.dp').forEach(x=>{let n=0;$$('.p',x).forEach(p=>{const ok=(!F.d||p.dataset.dept===F.d)&&(!F.g||p.dataset.g===F.g)&&(!w||p.dataset.text.includes(w));p.hidden=!ok;n+=ok});x.hidden=!n;$('h3 span',x).textContent=n;if(x.dataset.g==='off')unfold(x,!!w||F.g==='off'||x.dataset.open==='1');all+=x.hidden?0:n});
 $$('[data-v]',pop).forEach(b=>press(b,b.dataset.v===F[b.parentNode.dataset.f]));
 $('#picked').innerHTML=Object.keys(F).filter(k=>F[k]).map(k=>`<button type="button" data-un="${k}" aria-label="«去掉筛选»">${esc($(`[data-f=${k}] [data-v="${F[k]}"]`,pop).textContent)}</button>`).join('');
 $('#none').hidden=all>0;mem.set('f',{...F,w:q.value})}
// 点搜索栏才出筛选，点别处或按 Esc 收起
q.onfocus=q.onclick=()=>{pop.hidden=false};q.oninput=filter;
$('#seek').addEventListener('click',e=>{const b=e.target.closest('[data-v]'),u=e.target.closest('[data-un]');if(b)F[b.parentNode.dataset.f]=b.dataset.v;else if(u){F[u.dataset.un]='';e.stopPropagation()}else return;filter()});
document.addEventListener('pointerdown',e=>{if(!e.target.closest('#seek .find,#pop'))pop.hidden=true});
$('#seek').addEventListener('focusout',e=>{if(e.relatedTarget&&!$('#seek').contains(e.relatedTarget))pop.hidden=true});
addEventListener('keydown',e=>{if(e.key==='Escape'&&!pop.hidden){pop.hidden=true;q.blur()}});
const only=d=>{F.d=d;F.g='';q.value='';filter();go('projects')};
// 攒答复：只在页面里，复制出去才算数
let bag=mem.get('bag')||{},why=mem.get('why')||{};const cap=$('#cap');
// 输入框一直在：没点选项就是直接答复，点了就是补充；选「要改」的必须写，不然公司不知道改什么。why 里 q 是哪件事，t 是写的字
const txt=k=>(why[k]?.t||'').trim(),redo=k=>!!bag[k]&&['要改','«要改»'].some(x=>bag[k].endsWith(x)),lacks=k=>/^[AS]/.test(k)&&redo(k)&&!txt(k);
const full=()=>{const o={};for(const k in bag)o[k]=/^[AS]/.test(k)&&txt(k)?`${bag[k]}｜${txt(k)}`:bag[k];for(const k in why)if(!bag[k]&&txt(k))o[k]=why[k].q+'«：»'+txt(k).replace(/：|: /g,'«，»');return o};
function whys(){mem.set('why',why);$$('.why').forEach(x=>{const k=x.dataset.w;const a=x.nextElementSibling;if(a?.classList.contains('askb'))a.hidden=!APP||!txt(k)||!!bag[k];x.placeholder=redo(k)?'«哪里要改？写一句»':bag[k]?'«想补充的话，不写也行»':a&&APP?'«写答复，或者写个问题»':'«直接写答复也行»';x.setAttribute('aria-label',x.placeholder);if(document.activeElement!==x)x.value=why[k]?.t||''})}
document.addEventListener('input',e=>{const x=e.target;if(x.classList.contains('why')){const k=x.dataset.w;if(x.value)why[k]={q:x.dataset.q,t:x.value};else delete why[k];show()}});
$$('.sw').forEach(b=>b.dataset.now=b.getAttribute('aria-checked'));
// 已经处理掉的事，从攒着的答复里去掉
Object.keys(bag).forEach(k=>{const id=k.slice(2),ok=k==='cap'?cap&&bag.cap!==`«停线调到 ${cap.dataset.now}%»`:k==='auto'?bag.auto.startsWith('«打开»')===($('[data-k=auto]').dataset.now!=='true'):/^P-/.test(k)?PROJ[id]&&bag[k].includes('«打开»')!==PROJ[id].auto:/^S-/.test(k)?PROJ[id]&&PROJ[id].wait&&bag[k].includes(PROJ[id].wait):/^L-/.test(k)?PROJ[id]&&!PROJ[id].flow.length:/^H-/.test(k)?ORG[id]?.to&&!bag[k].endsWith(AIS[ORG[id].k]):k==='learn'?bag.learn.startsWith('«打开»')===($('[data-k=learn]').dataset.now!=='true'):k[0]==='K'||$$('[data-say]').some(b=>b.dataset.k===k&&b.dataset.say===bag[k]);if(!ok)delete bag[k]});
Object.keys(why).forEach(k=>{const q=k[0]==='S'?PROJ[k.slice(2)]?.head:$$('.why').find(x=>x.dataset.w===k)?.dataset.q;if(!q||q!==why[k].q)delete why[k]});
let bye=0;function show(){const n=Object.keys(full()).length;clearTimeout(bye);$('.bagw').classList.toggle('none',!n);$$('[data-say]').forEach(b=>press(b,b.dataset.k in bag?bag[b.dataset.k]===b.dataset.say:b.dataset.cur));$$('.sw').forEach(b=>b.setAttribute('aria-checked',(b.dataset.now==='true')!==(b.dataset.k in bag)));
 if(cap){cap.value=bag.cap?parseInt(bag.cap.match(/\d+/)[0]):cap.dataset.now;$('#capv').textContent=cap.value}
 $('#bagt').textContent=n?`«答好了 ${n} 条»`:'«点选项，或直接写字»';$('#bags').textContent=APP?n?'«点提交就记下»':'«答好后点提交»':n?'«复制后贴给合伙人才生效»':'«答好后一起复制给合伙人»';
 $('#copy').hidden=!n;$('#copy').textContent=APP?'«提交»':'«复制»';$('#go').hidden=n>0;mem.set('bag',bag);whys()}
// 在卡片上提问：马上送过去，回答写回这张卡片
document.addEventListener('click',async e=>{const b=e.target.closest('.askb');if(!b||b.disabled)return;const k=b.dataset.ask,t=txt(k);if(!t)return;b.disabled=true;
 try{const r=(await post('/do',{['Q-'+k]:t}))['Q-'+k];if(!r.ok)throw Error(r.msg);delete why[k];mem.set('why',why);again(['«问过去了»',r.ear==='lead'?'«负责人的对话收到了，回答会写在这张卡片上»':r.ear?'«合伙人收到了，会转给负责人，回答写在这张卡片上»':'«现在没有对话在听，下次醒来会回答，写在这张卡片上»'])}catch(x){b.disabled=false;note('«没问成»',x.message||'«连不上本机服务，重新打开 app 再试»')}});
// 新增：选一类，写需求，交给合伙人。没提交就关掉的，下次打开还在
const nb=$('#addb'),nx=$('#addx'),ny=$('#addy');let nk='project',going=false;
const draft=()=>{nx.readOnly=going;ny.disabled=going||!nx.value.trim();mem.set('add',{k:nk,t:nx.value})};
const kind=k=>{nk=k;$$('[data-add]',nb).forEach(b=>{const v=b.dataset.add===k;press(b,v);if(v){$('#addt').textContent=b.dataset.h;nx.placeholder=b.dataset.p}});draft()};
$('#add').onclick=()=>{const d=mem.get('add')||{};nx.value=d.t||'';$('#adde').hidden=true;ny.textContent=APP?'«提交»':'«复制»';kind(d.k||'project');nb.showModal();nx.focus()};
nx.oninput=draft;nx.onkeydown=e=>{if(e.key==='Enter'&&(e.metaKey||e.ctrlKey)&&!e.isComposing)$('form',nb).requestSubmit()};
nb.onpointerdown=e=>{if(e.target===nb)nb.close()};nb.onclick=e=>{const b=e.target.closest('[data-add]');if(b){kind(b.dataset.add);nx.focus()}else if(e.target.closest('#addn'))nb.close()};
$('form',nb).onsubmit=async e=>{e.preventDefault();const t=nx.value.trim(),k='N-'+nk;if(!t||going)return;going=ny.disabled=nx.readOnly=true;
 if(!APP){nb.close();going=nx.readOnly=false;const ok=await clip(`«新增»${nk==='any'?'':' '+$(`[data-add=${nk}]`,nb).textContent}«：»${t}`);if(ok)mem.set('add',null);return note(ok?'«已复制»':'«没复制成»',ok?'«贴给合伙人才生效»':'«写的内容还在，再点「新增」重试»')}
 try{const r=(await post('/do',{[k]:t}))[k];if(!r.ok)throw Error(r.msg);mem.set('add',null);nb.close();again(['«已经提交»',r.ear?'«合伙人收到了，正在安排»':'«合伙人下次醒来就办»'])}catch(x){going=false;draft();$('#adde').textContent=x.message||'«连不上本机服务，重新打开 app 再试»';$('#adde').hidden=false}};
// 记忆页：换部门、改规则、加规则
const RD=$$('#rds button'),rd=k=>{if(!RD.some(b=>b.dataset.rd===k))k=(RD.find(b=>+b.dataset.n&&b.dataset.rd!=='partner')||RD[0]).dataset.rd;RD.forEach(b=>press(b,b.dataset.rd===k));$$('.rd').forEach(x=>x.hidden=x.dataset.d!==k);mem.set('rd',k)};rd(mem.get('rd'));
const ru=$('#rub'),rf={text:$('#rut'),kinds:$('#ruk'),about:$('#rut2'),bad:$('#rub1'),good:$('#rug')};let rk='',rat='',saving=false;
const RT={pick:'«保存后立即生效，推荐新项目和立项时参考。»',run:'«保存后立即生效，项目负责人安排工作时照着办。»',all:'«保存后立即生效，并成为必须遵守的规则。尚未验收的任务也按它核对。»'},RP=['«用一句话写明在意什么、往哪边取舍，例如：封面的字体要醒目、美观，和画面协调»','«用一句话写明各部门都适用的经验，例如：先出小样，方向确认后再做完整版»'];
const lay=()=>{const top=(rk?rat:$('#rua').value)==='partner';$('#rukw').hidden=top;$('#ruq').hidden=!top;rf.text.placeholder=RP[+top];$('#rus').textContent=RT[top?rf.about.value:'all']};$('#rua').onchange=rf.about.onchange=lay;
const rule=(k,d)=>{rk=k;$('#ruh').textContent=k?'«修改规则»':'«新增规则»';$('#ruw').hidden=!!k;if(!k)$('#rua').value=mem.get('rd')||'partner';for(const x in rf)rf[x].value=d[x]||'';rf.about.value=d.about||'run';rat=d.at||'';lay();$('#rue').hidden=true;$('#ruy').textContent=APP?'«保存»':'«复制»';ru.showModal();rf.text.focus()};
document.addEventListener('click',e=>{const a=e.target.closest('[data-re]'),b=e.target.closest('[data-rd]');if(a)rule(a.dataset.re,JSON.parse(a.dataset.j));else if(b){rd(b.dataset.rd);if(b.dataset.rr)$('#r-'+b.dataset.rr)?.scrollIntoView({behavior:still?'auto':'smooth',block:'center'})}else if(e.target.closest('#rnew'))rule('',{})});
ru.onpointerdown=e=>{if(e.target===ru)ru.close()};$('#run').onclick=()=>ru.close();
$('form',ru).onsubmit=async e=>{e.preventDefault();const d={};for(const x in rf)d[x]=rf[x].value.trim();if(!d.text||saving)return;const k=rk?'Rset:'+rk:'Rnew:'+$('#rua').value;
 if(!APP){ru.close();const ok=await clip(`${rk?'«修改规则»':'«新增规则»'} ${rk||$('#rua').selectedOptions[0].textContent}«：»${[d.text,$('#ruq').hidden?d.kinds&&'«适用的成品»«：»'+d.kinds:rf.about.selectedOptions[0].textContent,d.bad&&'«反例»«：»'+d.bad,d.good&&'«正例»«：»'+d.good].filter(Boolean).join('«，»')}`);return note(ok?'«已复制»':'«没复制成»','«贴给合伙人才生效»')}
 saving=true;try{const r=(await post('/do',{[k]:JSON.stringify(d)}))[k];if(!r.ok)throw Error(r.msg);ru.close();again(['«已经保存»',$('#ruq').hidden||d.about==='all'?'«尚未验收的任务也按它核对»':''])}catch(x){$('#rue').textContent=x.message||'«连不上本机服务，重新打开 app 再试»';$('#rue').hidden=false}finally{saving=false}};
// 图点开放大，左右键换一张
const big=document.body.appendChild(Object.assign(document.createElement('dialog'),{className:'big'}));let zs=[],zi=0;
const zoom=i=>{zi=(i+zs.length)%zs.length;const z=zs[zi];big.innerHTML=`<img src="${esc(z.dataset.zoom)}" alt=""><p>${esc(z.dataset.name)}</p><nav>${zs.length>1?`<button type="button" data-z="-1">«上一张»</button><button type="button" data-z="1">«下一张»</button>`:''}<button type="button" data-z="0">«关掉»</button></nav>`};
document.addEventListener('click',e=>{const z=e.target.closest('[data-zoom]');if(!z)return;zs=[...z.closest('.shots').querySelectorAll('[data-zoom]')];zoom(zs.indexOf(z));big.showModal()});
big.onclick=e=>{const b=e.target.closest('[data-z]');if(!b||b.dataset.z==='0'){if(e.target===big||b)big.close()}else zoom(zi+ +b.dataset.z)};big.onkeydown=e=>{const d={ArrowLeft:-1,ArrowRight:1}[e.key];if(d&&zs.length>1)zoom(zi+d)};
// 带图的卡片高矮差很多：按各自的高度往上靠，不留大块空白
const pack=f=>{const c=[...f.children],on=c.some(x=>x.classList.contains('md'))&&getComputedStyle(f).gridTemplateColumns.split(' ').length>1;f.classList.toggle('pk',on);c.forEach(x=>x.style.gridRowEnd='');if(on){const h=c.map(x=>x.offsetHeight);c.forEach((x,i)=>x.style.gridRowEnd='span '+Math.ceil((h[i]+18)/2))}};
const ro=new ResizeObserver(es=>new Set(es.map(e=>e.target.classList.contains('feat')?e.target:e.target.parentElement)).forEach(f=>f&&requestAnimationFrame(()=>pack(f)))),packs=()=>$$('.feat').forEach(f=>{ro.observe(f);[...f.children].forEach(x=>ro.observe(x));pack(f)});packs();
// 待办页三列或一列，记在这台电脑上
const cols=n=>{root.classList.toggle('one',n==='1');$$('[data-cols]').forEach(b=>press(b,b.dataset.cols===n))};cols(kept.get('cols','3'));
$('#cols').onclick=e=>{const b=e.target.closest('[data-cols]');if(b){kept.set('cols',b.dataset.cols);cols(b.dataset.cols)}};
const put=(k,t)=>{if(bag[k]===t||t===null)delete bag[k];else bag[k]=t;show()};
if(cap)cap.oninput=()=>{if(cap.value===cap.dataset.now)delete bag.cap;else bag.cap=`«停线调到 ${cap.value}%»`;show()};
const note=(a,b,stay)=>{$('#bagt').textContent=a;$('#bags').textContent=b;$('.bagw').classList.remove('none');$('#go').hidden=!/合伙人|partner/i.test(b);clearTimeout(bye);if(!stay)bye=setTimeout(show,8000)};
const clip=async t=>{try{await navigator.clipboard.writeText(t);return true}catch(e){const a=document.createElement('textarea');a.value=t;document.body.append(a);a.select();const ok=document.execCommand('copy');a.remove();return ok}};
// 开新对话的提示词：复制了贴到新对话里
document.addEventListener('click',async e=>{const b=e.target.closest('[data-copy]');if(!b)return;const t=b.textContent;b.textContent=await clip(b.dataset.copy)?'«已复制»':'«没复制成»';setTimeout(()=>{b.textContent=t},1800)});
$('#copy').onclick=async()=>{const miss=Object.keys(bag).find(lacks);if(miss){const x=$$('.why').find(x=>x.dataset.w===miss&&x.offsetParent);if(!x)go('asks');note('«还差一句话»','«写一下哪里要改，再提交»',1);$('#copy').hidden=false;setTimeout(()=>$$('.why').find(x=>x.dataset.w===miss&&x.offsetParent)?.focus(),50);return}
 if(APP){const c=$('#copy');if(c.disabled)return;c.disabled=true;c.textContent='«在记»';try{const r=await post('/do',full()),bad=[],n=Object.values(r).filter(x=>x.ok).length;let relay=0;
  for(const k in r)if(r[k].ok){delete bag[k];delete why[k];relay+=!!r[k].relay}else bad.push(r[k].msg);mem.set('bag',bag);mem.set('why',why);
  again([n?`«记下了 ${n} 条»`:'«没记成»',bad.length?`«${bad.length} 条没成：${bad[0]}»`:relay?Object.values(r).some(x=>x.ok&&x.relay&&!x.ear)?relay===n?'«合伙人下次醒来会转给负责人»':`«其中 ${relay} 条合伙人下次醒来会转给负责人»`:'«负责的对话收到了，会接着做»':Object.values(r).some(x=>x.ok&&x.ear)?'«已经生效，负责的对话会接着做»':'«已经生效»'])}catch(e){c.disabled=false;show();note('«没提交成»',e.message||'«连不上本机服务，重新打开 app 再试»')}return}
 const ok=await clip(Object.values(full()).join('\n'));
 $('#copy').textContent=ok?'«已复制»':'«没复制成»';$('#go').hidden=!ok};
// 额度走势：实线是查到的，虚线是照现在的速度推的
function draw(){$$('.view.on .chart').forEach(box=>{const W=box.clientWidth,h=box.clientHeight,D=DATA;if(!W)return;if(!D){box.innerHTML='';box.style.height='auto';return}
 const L=4,R=W-4,T=34,B=h-22,x=v=>L+(R-L)*v/168,y=v=>B-(B-T)*Math.min(v,100)/100,t0=new Date(D.start.replace(' ','T')),day=v=>{const d=new Date(+t0+v*36e5);return'«周日 周一 周二 周三 周四 周五 周六»'.split(' ')[d.getDay()]};
 const pts=[[0,0],...D.log],line=pts.map(p=>[x(p[0]),y(p[1])]),z=line[line.length-1],end=D.end===null?null:D.end>100?[x(D.h+(100-D.used)*D.h/D.used),y(100)]:[x(168),y(D.end)],id=box.classList.contains('big')?'b':'a';
 box.innerHTML=`<svg role="img" aria-label="«本周已用 ${D.used}%，停线 ${D.cap}%»${D.end===null?'':`«，照现在的速度重置时约 ${Math.round(D.end)}%»`}"><defs><linearGradient id="g${id}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--l1)" stop-opacity=".18"/><stop offset="1" stop-color="var(--l1)" stop-opacity="0"/></linearGradient><linearGradient id="h${id}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--l2)" stop-opacity=".45"/><stop offset="1" stop-color="var(--l2)" stop-opacity="0"/></linearGradient></defs>
 <line x1="${L}" x2="${R}" y1="${B}" y2="${B}" stroke="var(--line)"/><line x1="${L}" x2="${R}" y1="${y(D.cap)}" y2="${y(D.cap)}" stroke="var(--l2)" stroke-width="2"/><text class="cap" x="${L}" y="${y(D.cap)-7}">«停线 ${D.cap}%»</text>
 <path d="M${line.join('L')}L${z[0]},${B}L${line[0][0]},${B}Z" fill="url(#g${id})"/><rect class="band" width="24" rx="4" fill="url(#h${id})"/><path d="M${line.join('L')}" fill="none" stroke="var(--l1)" stroke-width="2.500" stroke-linejoin="round"/>
 ${end?`<path d="M${z}L${end}" fill="none" stroke="var(--l1)" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round"/>`:''}
 ${[0,1,2,3,4,5,6].map(i=>`<text x="${x(i*24+12)}" y="${h-4}" text-anchor="middle">${day(i*24+12)}</text>`).join('')}<circle class="pt" r="5" fill="var(--card)" stroke="var(--l1)" stroke-width="3"/></svg><div class="tip"><span></span><b></b></div>`;
 const val=v=>{if(v>=D.h)return D.end===null?null:Math.min(D.end*v/168,100);for(let i=1;i<pts.length;i++)if(pts[i][0]>=v){const a=pts[i-1],b=pts[i];return a[1]+(b[1]-a[1])*(v-a[0])/((b[0]-a[0])||1)}return D.used};
 const at=v=>{let u=val(v);if(u===null){v=D.h;u=D.used}const X=x(v),Y=y(u),t=$('.tip',box),now=Math.abs(v-D.h)<1,b=$('.band',box);b.setAttribute('x',X-12);b.setAttribute('y',Y);b.setAttribute('height',Math.max(0,B-Y));$('.pt',box).setAttribute('cx',X);$('.pt',box).setAttribute('cy',Y);
  t.children[0].textContent=now?'«现在»':`«${day(v)} ${new Date(+t0+v*36e5).getHours()} 点»`+(v>D.h?'«，推算»':'');t.children[1].textContent=(v>D.h&&!now?'«约 »':'')+Math.round(u)+'%';const w=t.offsetWidth/2;t.style.left=Math.min(Math.max(X,w),W-w)+'px';t.style.top=Math.max(Y-12,t.offsetHeight)+'px'};
 at(D.h);box.onpointermove=e=>at(Math.max(0,Math.min(168,(e.clientX-box.getBoundingClientRect().left-L)/(R-L)*168)));box.onpointerleave=()=>at(D.h)})}
addEventListener('resize',draw);
// 开页：回到刷新前的样子
const f=mem.get('f');if(f){for(const k in F)if($(`[data-f=${k}] [data-v="${f[k]}"]`,pop))F[k]=f[k];q.value=f.w||''}
filter();if(!location.hash&&mem.get('at'))try{history.replaceState(null,'',mem.get('at'))}catch(e){}
route(true);$('.main').scrollTop=RE.y||0;if(innerWidth<900)scrollTo(0,RE.wy||0);if(RE.msg)note(...RE.msg);
// 文件链接：网页不许直接开本机文件，交给 app 用默认程序打开
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="file:"]');if(!a||!APP)return;e.preventDefault();post('/open',{path:decodeURIComponent(new URL(a.href).pathname)}).then(r=>{if(!r.ok)note('«没打开»',r.msg)}).catch(x=>note('«没打开»',x.message))});
let down=false;addEventListener('pointerdown',()=>{down=true});['pointerup','pointercancel','blur'].forEach(k=>addEventListener(k,()=>{down=false}));
const busy=()=>down||big.open||nb.open||$$('video,audio').some(v=>!v.paused&&!v.ended)||$('#copy').disabled||!pop.hidden||!!document.activeElement?.classList.contains('why');
if(APP){let v=null,miss=0;const look=async()=>{try{const n=(await(await fetch('/v')).json()).v;if(miss>1)show();miss=0;if(v===null)v=n;else if(n!==v&&!busy())return again()}catch(e){if(++miss===2)note('«连不上本机服务»','«重新打开 app 就好»',1)}setTimeout(look,2000)};look()}
else setInterval(()=>{if(!busy()&&cur!=='people'&&cur!=='p')again()},120000);
"""


def render(s, y, ev, plan):
    LOOK.clear(), MARK.clear()
    kept, every = [p for p in s["projects"].values() if p.get("end") == "pack"], s
    s = trim(s)
    LOOK.update(looks.pictures([*s["projects"].values(), *kept]))
    MARK.update(looks.letters([*s["projects"].values(), *kept], {i: x["icon"] for i, x in LOOK.items() if x["icon"] and not x["icon"].startswith("img/")}))
    for i, n in enumerate(x for x in depts(s) if x["id"] not in HUE):
        HUE[n["id"]] = MORE[i % len(MORE)]
    me = s["org"]["user"]["name"]
    me = "" if me == _("你") else me
    rows = co.todo_list(s)
    act, info = [r for r in rows if r[2]["kind"] != "info"], [r for r in rows if r[2]["kind"] == "info"]
    global FOUND
    FOUND = lambda k: co.found_media(s, k)
    V, wait, sent = {p["id"]: view(s, y, p) for p in s["projects"].values()}, [], []
    CARDS = {p["id"]: todo_of(s, y, p, act) for p in s["projects"].values()}
    for i, v in V.items():
        v["n"] = len(CARDS[i])
    for p, x in waiting(s, y):
        (sent if said(s, p, x) else wait).append((p, x))
    told = [(k, m) for k in s["asks"].values() if k["state"] == "open" and (m := co.replied(s, k))]
    tip, d = forecast(plan)
    if d:
        a = co.parse_ts(plan["week_start"])
        d["log"] = [[(co.parse_ts(u["t"]) - a).total_seconds() / 3600, u["used"]] for u in ([u for u in s["usage_log"] if u.get("ai", "claude") == plan["ai"]] or [plan]) if u["resets"] == plan["resets"]]
    n = len(act) + len(wait)
    nav = lambda k: f'<button type="button" class="ri" data-go="{k}" aria-label="{VIEWS[k]}">{I[k]}<span class="tx">{VIEWS[k]}</span>{f"<em>{n}</em>" if k == "asks" and n else ""}</button>'
    quota = (f'<button type="button" class="rq" data-go="usage">{_("自动跑着，") if s["config"]["autopilot"] else ""}{_("本周用了 {:g}%", plan["used"])}<i><b style="width:{min(plan["used"], 100):g}%"></b><u style="left:{plan["cap"]}%"></u></i></button>' if "used" in plan else "")
    rail = (f'<div class="rb"><span class="logo">{LOGO}</span><span class="tx" id="hey">{_("螃蟹公司")}</span></div><div class="rn">{"".join(nav(k) for k in VIEWS if k != "set")}</div>'
            f'<div class="rp"><span class="cap tx">{_("置顶项目")}</span><div id="pins"></div><div class="hint tx">{_("常看的项目，点它卡片上的图钉，就会留在这里")}</div></div>{quota}{nav("set")}'
            f'<button type="button" class="ri fix" id="fix" aria-pressed="false" aria-label="{_("展开侧边栏")}">{I["fix"]}<span class="tx">{_("展开侧边栏")}</span></button>')
    urgent = sum(1 for r in act if r[0] >= 100)
    titles = {**dict(VIEWS.items()), "rules": _("公司记住了什么"), "skills": _("公司会用的 skill"), "home": (_("{} 件事等你", n) + (_("，{} 件今天就要", urgent) if urgent else "")) if n else _("今天没有等你的事"), "asks": _("等你处理的事"), "people": _("公司里都有谁"), "usage": _("额度够不够"), "log": _("公司做过什么")}
    body = {"home": home(s, V, act, wait, tip), "asks": asks(s, act, wait, info, sent, told), "projects": projects(s, V, kept), "people": '<div class="tr" id="tree"></div>', "usage": usage(s, plan, tip), "rules": rules(s), "skills": skills(s), "log": records({**s, "tasks": {**s["tasks"], **{i: t for i, t in every["tasks"].items() if any(t["project"] == p["id"] for p in kept)}}}, ev), "set": settings(s, plan)}
    old = y.get("_t") and (co.now() - co.parse_ts(y["_t"])).total_seconds() > 86400
    say_it = lambda x: re.sub("«(.+?)»", lambda m: _(m[1]), x)  # 样式和脚本里要翻译的字用 « » 括着
    js = lambda x: json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")
    return (f'<!doctype html><html lang="{"zh-CN" if lang.now == "zh" else lang.now}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<meta name="app" content=""><title>{_("螃蟹公司")}</title><style>{say_it(CSS)}</style></head><body><div class="win"><nav class="rail" aria-label="{_("换页")}">{rail}'
            f'</nav><aside class="side" id="pm"></aside>'
            f'<main class="main"><div class="head"><div class="ttl"><span id="tic"></span><div><div class="eye"><span id="hi">{_("进度是 {} 的，可能旧了", E(y["_t"][5:])) if old else ""}</span></div><h1 id="title">{_("公司总看板")}</h1></div></div><div id="cols" role="group" aria-label="{_("卡片怎么排")}"><button type="button" data-cols="3" aria-label="{_("三列")}" title="{_("三列")}">{I["c3"]}</button><button type="button" data-cols="1" aria-label="{_("一列，图和视频看得更大")}" title="{_("一列")}">{I["c1"]}</button></div><button type="button" id="add">{I["plus"]}{_("新增")}</button><button type="button" class="btn" id="pinit" hidden>{I["pin"]}<span></span></button></div>'
            + "".join(f'<section class="view" id="v-{k}" aria-label="{VIEWS[k]}">{v}</section>' for k, v in body.items())
            + f'<section class="view" id="v-p" aria-label="{_("项目详情")}"></section>'
            + f"</main></div>{bag(s)}{add_box()}{rule_box(s)}<script>const DATA={js(d)},ME={js(me)},TITLES={js(titles)},AIS={js(can_give(s))},ORG={js(org_data(s, V))},PROJ={js(project_data(s, y, V, CARDS))},ICON={js({k: I[k] for k in (*HUE, 'user', 'send', 'people', 'self', 'un') if k in I})},HUE={js(HUE)};{say_it(JS)}</script></body></html>")
