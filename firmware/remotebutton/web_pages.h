// Static web pages served by the firmware.
#pragma once
#include <pgmspace.h>

static const char PAGE_STYLE[] PROGMEM = R"CSS(
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;margin:0;background:#f4f5f7;color:#1d2330}
main{max-width:480px;margin:0 auto;padding:16px}
h1{font-size:1.3rem;margin:8px 0 16px}
.card{background:#fff;border-radius:12px;padding:16px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.state{display:flex;align-items:center;gap:12px;font-size:1.4rem;font-weight:600}
.dot{width:18px;height:18px;border-radius:50%;background:#999}
.on .dot{background:#2bb24c}.off .dot{background:#d33}.sleep .dot{background:#f0a020}
.meta{color:#667;font-size:.85rem;margin-top:8px;line-height:1.6}
.btns{display:grid;grid-template-columns:1fr 1fr;gap:10px}
button{font-size:1rem;padding:14px 8px;border:0;border-radius:10px;background:#2f6fed;color:#fff;cursor:pointer}
button.sub{background:#5a6478}button.warn{background:#d9822b}button.danger{background:#c62828}
button:disabled{opacity:.5;cursor:default}
label{display:block;font-size:.9rem;margin:12px 0 4px}
input,select{width:100%;font-size:1rem;padding:10px;border:1px solid #ccd;border-radius:8px}
#msg{min-height:1.4em;margin-top:10px;font-size:.9rem}
a{color:#2f6fed}
)CSS";

static const char PAGE_INDEX[] PROGMEM = R"HTML(<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RemoteButton</title><link rel="stylesheet" href="/style.css"></head>
<body><main>
<h1>RemoteButton</h1>
<div class="card">
  <div id="st" class="state"><span class="dot"></span><span id="stText">取得中…</span></div>
  <div class="meta" id="meta"></div>
</div>
<div class="card btns">
  <button id="bOn" onclick="act('on')">電源ON</button>
  <button id="bOff" class="sub" onclick="act('off')">シャットダウン</button>
  <button class="sub" onclick="act('power')">電源ボタン（短押し）</button>
  <button class="warn" onclick="confirm('リセットしますか？保存していない作業は失われます。')&&act('reset')">リセット</button>
  <button class="danger" style="grid-column:1/3" onclick="confirm('強制的に電源を切りますか？（電源ボタン長押し）')&&act('force-off')">強制OFF（長押し）</button>
</div>
<div id="msg"></div>
<p class="meta"><a href="/setup">設定</a></p>
</main>
<script>
const L={on:'電源ON',off:'電源OFF',sleep:'スリープ',unknown:'判定中'};
async function api(p,m){const r=await fetch(p,{method:m||'GET',headers:{'X-Requested-With':'fetch'}});
 const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||r.status);return j;}
function fmt(s){const d=Math.floor(s/86400),h=Math.floor(s/3600)%24,m=Math.floor(s/60)%60;return (d?d+'日 ':'')+h+'時間'+m+'分';}
async function upd(){try{const s=await api('/api/status');
 st.className='state '+s.pc;stText.textContent=L[s.pc]||s.pc;
 bOn.disabled=s.pc==='on';bOff.disabled=s.pc!=='on';
 meta.innerHTML='PLED: '+(s.pled?'点灯':'消灯')+(s.busy?' / <b>ボタン操作中</b>':'')+
  '<br>最後の操作: '+(s.last_action||'なし')+(s.last_action?'（'+fmt(s.last_action_ago)+'前）':'')+
  '<br>Wi-Fi: '+s.ssid+' ('+s.rssi+' dBm) / '+s.ip+'<br>稼働時間: '+fmt(s.uptime)+' / FW '+s.version;
}catch(e){stText.textContent='接続できません';}}
async function act(a){msg.textContent='送信中…';try{const r=await api('/api/'+a,'POST');msg.textContent=r.message||'OK';}
 catch(e){msg.textContent='エラー: '+e.message;}setTimeout(upd,500);}
upd();setInterval(upd,2000);
</script></body></html>)HTML";
