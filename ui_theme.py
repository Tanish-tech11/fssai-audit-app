"""Visual layer for the FSSAI Label Audit app: editorial audit-desk theme, splash, login and About content.

Only presentation lives here. Authentication, audit logic and data access remain in app.py.
"""
import html
import re

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=Inter:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');
:root{
  --paper:#f4f2ec; --paper-2:#ece9e0; --card:#fdfcf8; --ink:#15231d; --ink-2:#22352c;
  --forest:#0e2b21; --forest-2:#14382b; --forest-3:#1d5440; --moss:#3f6b58;
  --sage:#e6ede7; --sage-2:#d6e2d9; --brass:#a98448; --brass-2:#c9a96a;
  --line:#ddd8cc; --line-2:#cbc5b7; --muted:#6c726c; --muted-2:#8b908a;
  --red:#9e4136; --red-bg:#f7ebe8; --green:#1d6a4d; --green-bg:#e7f1eb;
  --serif:"Newsreader",Georgia,"Times New Roman",serif;
  --sans:"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,Consolas,monospace;
  --r:10px;
  --shadow-card:0 1px 1px rgba(21,35,29,.04),0 14px 36px -26px rgba(21,35,29,.28);
  --shadow-lift:0 2px 2px rgba(21,35,29,.05),0 24px 48px -24px rgba(21,35,29,.32);
  --login-left:max(330px,43vw);
}
html,body{background:var(--paper)!important;}
.stApp{
  background-color:var(--paper)!important;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.82' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.045'/%3E%3C/svg%3E")!important;
  background-attachment:fixed!important;
  color:var(--ink)!important; font-family:var(--sans)!important;
}
#MainMenu,footer,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],[data-testid="stAppDeployButton"]{display:none!important;visibility:hidden!important;}
[data-testid="InputInstructions"]{display:none!important;}
header[data-testid="stHeader"]{display:none!important;}
[data-testid="stMain"]{background:transparent!important;}
.stMainBlockContainer{padding:1.4rem clamp(20px,3vw,40px) 3rem!important; max-width:1320px!important;}
[data-testid="stMainBlockContainer"] [data-testid="stMarkdownContainer"] p{font-size:13.5px; line-height:1.6;}
[data-testid="stMarkdownContainer"] h1{font-family:var(--serif); font-weight:400; letter-spacing:-.015em; color:var(--ink);}
[data-testid="stMarkdownContainer"] h2{font-family:var(--serif); font-weight:400; font-size:25px; color:var(--ink);}
[data-testid="stMarkdownContainer"] h3{font-family:var(--serif); font-weight:400; font-size:20px; color:var(--ink);}
[data-testid="stCaptionContainer"] p{font-size:10.5px!important; color:var(--muted)!important; line-height:1.55!important;}
::selection{background:#cfe0d4; color:var(--ink);}

/* ---------------- sidebar ---------------- */
[data-testid="stSidebar"]{
  width:236px!important; min-width:236px!important; max-width:236px!important;
  background:linear-gradient(180deg,#0f2a20 0%,#0c2219 100%)!important;
  border-right:1px solid rgba(255,255,255,.06)!important;
}
[data-testid="stSidebar"] > div:first-child{width:236px!important;}
[data-testid="stSidebarContent"]{width:236px!important; background:transparent!important; display:flex!important; flex-direction:column!important; padding:0!important; scrollbar-width:none;}
[data-testid="stSidebarContent"]::-webkit-scrollbar{width:0!important; height:0!important; display:none!important;}
[data-testid="stSidebarHeader"]{display:none!important;}
[data-testid="stSidebarUserContent"]{padding:22px 14px 16px!important; display:flex; flex-direction:column; flex:1 1 0%!important; min-height:0; width:100%!important;}
[data-testid="stSidebarUserContent"] > div{flex:1; display:flex; flex-direction:column; min-width:0;}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]{gap:6px!important; flex:1; display:flex; flex-direction:column; min-height:0;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"]{margin-bottom:0!important;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{color:inherit; margin:0;}
[data-testid="stSidebar"] .st-key-menu, [data-testid="stSidebar"] [data-testid="stRadio"]{width:100%!important;}
.side-brand{display:flex; align-items:center; gap:11px; padding:0 6px 17px; border-bottom:1px solid rgba(255,255,255,.08); margin-bottom:6px;}
.side-brand-mark{width:34px; height:34px; flex:0 0 34px; border-radius:50%; border:1px solid rgba(201,169,106,.6); display:grid; place-items:center; background:radial-gradient(circle at 35% 30%,#1a4434,#0b2118); box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 8px 16px -8px rgba(0,0,0,.7);}
.side-brand-mark svg{width:17px; height:17px;}
.side-brand-name{font-family:var(--serif); font-size:20px; letter-spacing:.01em; color:#f1ede0; line-height:1;}
.side-brand-sub{font-family:var(--mono); font-size:8.5px; letter-spacing:.16em; text-transform:uppercase; color:rgba(223,230,221,.48); margin-top:5px;}
.side-cap{font-family:var(--mono); font-size:9px; letter-spacing:.18em; text-transform:uppercase; color:rgba(223,230,221,.38); padding:4px 10px 4px;}
[data-testid="stSidebar"] [data-testid="stRadio"]{margin:0!important;}
[data-testid="stSidebar"] [data-testid="stRadioGroup"]{gap:2px!important; display:flex; flex-direction:column; width:100%;}
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div{width:100%;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{
  position:relative; display:flex!important; align-items:center!important; gap:11px;
  width:100%!important; box-sizing:border-box!important; padding:10px 11px!important; margin:0!important; border-radius:7px!important;
  background:transparent!important; color:rgba(223,230,221,.72)!important; cursor:pointer;
  font-family:var(--sans)!important; font-size:12.5px!important; font-weight:500!important;
  transition:background .18s ease,color .18s ease;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{background:rgba(255,255,255,.05)!important; color:#fff!important;}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]{background:rgba(238,233,218,.09)!important; color:#f7f4ea!important;}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]::after{content:""; position:absolute; left:0; top:9px; bottom:9px; width:2px; background:var(--brass-2); border-radius:2px;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div{display:flex!important; align-items:center!important; gap:11px; width:100%; padding:0!important;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child{display:none!important;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] [data-testid="stMarkdownContainer"] p{font-family:var(--sans)!important; font-size:12.5px!important; font-weight:500!important; color:inherit!important; line-height:1.2!important; margin:0!important;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]::before{
  content:""; flex:0 0 16px; width:16px; height:16px; background:currentColor;
  -webkit-mask:var(--navico) center/16px 16px no-repeat; mask:var(--navico) center/16px 16px no-repeat; opacity:.75;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]::before{color:var(--brass-2); opacity:1;}
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(1) [data-testid="stRadioOption"]{--navico:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round'%3E%3Cpath d='M12 5v14M5 12h14'/%3E%3C/svg%3E");}
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(2) [data-testid="stRadioOption"]{--navico:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 12a8 8 0 1 0 2.4-5.7L4 8.6'/%3E%3Cpath d='M4 4.6v4h4M12 7.5V12l3 2'/%3E%3C/svg%3E");}
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(3) [data-testid="stRadioOption"]{--navico:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round'%3E%3Cpath d='M4 7h16M4 12h16M4 17h10'/%3E%3Ccircle cx='18.5' cy='17' r='2.4'/%3E%3C/svg%3E");}
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(4) [data-testid="stRadioOption"]{--navico:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round'%3E%3Ccircle cx='9' cy='8' r='3.2'/%3E%3Cpath d='M3.5 19c.6-3 2.8-4.5 5.5-4.5s4.9 1.5 5.5 4.5M16 5.5a3 3 0 0 1 0 5.8M18 19c-.2-1.9-.9-3.2-2-4'/%3E%3C/svg%3E");}
.st-key-nav_about button{
  width:100%; display:flex!important; align-items:center; justify-content:flex-start!important; gap:11px;
  background:transparent!important; border:0!important; box-shadow:none!important; min-height:0!important;
  color:rgba(223,230,221,.72)!important; font-family:var(--sans)!important; font-size:12.5px!important;
  font-weight:500!important; padding:10px 11px!important; border-radius:7px!important;
}
.st-key-nav_about button:hover{background:rgba(255,255,255,.05)!important; color:#fff!important;}
.st-key-nav_about button p{font-family:var(--sans)!important; font-size:12.5px!important; font-weight:500!important; color:inherit!important; margin:0!important;}
.st-key-nav_about button::before{
  content:""; width:16px; height:16px; flex:0 0 16px; background:currentColor; opacity:.75;
  -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 20h16M6 20V9l6-5 6 5v11M10 20v-5h4v5'/%3E%3C/svg%3E") center/16px 16px no-repeat;
  mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 20h16M6 20V9l6-5 6 5v11M10 20v-5h4v5'/%3E%3C/svg%3E") center/16px 16px no-repeat;
}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.side-bottom){margin-top:auto;}
.side-bottom{display:flex; flex-direction:column; gap:10px; padding-top:10px;}
.side-version{border:1px solid rgba(255,255,255,.1); border-radius:9px; padding:11px 12px; margin:0 2px; background:rgba(0,0,0,.14);}
.side-version .sv-top{display:flex; justify-content:space-between; align-items:center; font-family:var(--mono); font-size:9px; letter-spacing:.14em; text-transform:uppercase; color:rgba(223,230,221,.42);}
.side-version .sv-top i{width:5px; height:5px; border-radius:50%; background:#58b98f; display:inline-block; box-shadow:0 0 0 3px rgba(88,185,143,.16);}
.side-version .sv-main{font-family:var(--serif); font-size:17px; color:#f1ede0; margin-top:4px; line-height:1.15;}
.side-version .sv-sub{font-size:10.5px; color:rgba(223,230,221,.48); margin-top:2px;}
.side-user{display:flex; align-items:center; gap:10px; padding:12px 8px 2px; border-top:1px solid rgba(255,255,255,.08);}
.side-user .avatar{width:30px; height:30px; flex:0 0 30px; border-radius:50%; display:grid; place-items:center; font-size:10.5px; font-weight:600; color:#12241c; background:linear-gradient(145deg,#e4d3ae,#c2a061); border:1px solid rgba(255,255,255,.25);}
.side-user .su-name{font-size:11.5px; color:#edf0e8; font-weight:500; line-height:1.2; word-break:break-word;}
.side-user .su-role{font-size:10px; color:rgba(223,230,221,.42); margin-top:2px; text-transform:capitalize;}
.st-key-logout button{
  width:100%; background:rgba(255,255,255,.035)!important; border:1px solid rgba(255,255,255,.1)!important;
  color:rgba(223,230,221,.7)!important; font-size:11px!important; font-weight:500!important; min-height:34px!important;
  border-radius:7px!important; box-shadow:none!important; gap:7px;
}
.st-key-logout button:hover{background:rgba(255,255,255,.07)!important; color:#fff!important;}
.st-key-logout button p{font-size:11px!important; font-weight:500!important; color:inherit!important;}
.stApp [data-testid="stSidebar"] [data-testid="stExpander"]{background:rgba(0,0,0,.16)!important; border:1px solid rgba(255,255,255,.1)!important; border-radius:9px!important; box-shadow:none!important;}
.stApp [data-testid="stSidebar"] [data-testid="stExpander"] summary{font-size:11.5px!important; color:#dfe6dd!important; padding:8px 11px!important; background:transparent!important; border-radius:8px!important;}
.stApp [data-testid="stSidebar"] [data-testid="stExpander"] summary:hover{background:rgba(255,255,255,.05)!important;}
.stApp [data-testid="stSidebar"] [data-testid="stExpander"] summary p{font-size:11.5px!important; color:#dfe6dd!important; font-weight:500!important;}
.stApp [data-testid="stSidebar"] [data-testid="stExpander"] summary svg, .stApp [data-testid="stSidebar"] [data-testid="stExpander"] summary [data-testid="stIconMaterial"]{color:rgba(223,230,221,.6)!important;}
.stApp [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stCaptionContainer"]{opacity:1!important;}
.stApp [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stCaptionContainer"] p{font-size:9.5px!important; color:rgba(223,230,221,.5)!important; line-height:1.55!important;}
.stApp [data-testid="stSidebar"] [data-testid="stExpander"] button{background:rgba(255,255,255,.06)!important; border:1px solid rgba(255,255,255,.12)!important; color:#edf0e8!important; font-size:11px!important; min-height:32px!important; border-radius:6px!important; box-shadow:none!important;}
.stApp [data-testid="stSidebar"] [data-testid="stExpander"] button p{color:#edf0e8!important; font-size:11px!important;}

/* ---------------- top bar ---------------- */
.st-key-topbar{border-bottom:1px solid var(--line); margin-bottom:24px; padding-bottom:8px;}
.st-key-topbar [data-testid="stHorizontalBlock"]{align-items:center!important; gap:12px!important;}
.topbar-crumb{font-size:11.5px; color:var(--muted); padding-top:2px; letter-spacing:.01em;}
.topbar-crumb b{color:var(--ink); font-weight:500;}
.dot-sep{color:#c4bfb1; margin:0 5px;}
.top-avatar{width:28px; height:28px; border-radius:50%; background:#14382b; color:#e9e4d5; display:grid; place-items:center; font-size:10px; font-weight:600; letter-spacing:.02em; border:2px solid #fff; box-shadow:0 0 0 1px var(--line-2); margin-left:auto;}
.stMain .st-key-about_top button{display:inline-flex!important; align-items:center!important; gap:6px; background:transparent!important; border:0!important; box-shadow:none!important; padding:0!important; min-height:0!important; height:auto!important; color:var(--muted)!important; font-size:11.5px!important; font-weight:500!important;}
.stMain .st-key-about_top button::before{content:""; width:13px; height:13px; flex:0 0 13px; background:currentColor; -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 20h16M6 20V9l6-5 6 5v11M10 20v-5h4v5'/%3E%3C/svg%3E") center/13px 13px no-repeat; mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 20h16M6 20V9l6-5 6 5v11M10 20v-5h4v5'/%3E%3C/svg%3E") center/13px 13px no-repeat;}
.stMain .st-key-about_top button p{font-size:11.5px!important; color:inherit!important; font-weight:500!important; line-height:1.2!important;}
.stMain .st-key-about_top button:hover{color:var(--ink)!important; background:transparent!important; transform:none!important; box-shadow:none!important;}

/* ---------------- page head ---------------- */
.page-head{display:flex; align-items:flex-end; justify-content:space-between; gap:24px; margin-bottom:24px; flex-wrap:wrap;}
.overline{font-family:var(--mono); font-size:9.5px; letter-spacing:.2em; text-transform:uppercase; color:var(--brass); margin-bottom:10px; display:flex; align-items:center; gap:8px;}
.overline::before{content:""; width:18px; height:1px; background:var(--brass); opacity:.7;}
.page-head h1{font-family:var(--serif); font-weight:400; font-size:40px; line-height:1.02; letter-spacing:-.018em; color:var(--ink); margin:0; padding:0;}
.page-head h1 em{font-style:italic; color:var(--forest-3);}
.page-head .lede{font-size:13px; color:var(--muted); max-width:540px; margin-top:10px; line-height:1.65;}
.brief-head{display:flex; align-items:flex-end; gap:22px; flex-wrap:wrap;}
.head-meta{display:flex; gap:26px; padding-bottom:4px;}
.head-meta div{font-size:11px; color:var(--muted);}
.head-meta strong{display:block; font-family:var(--serif); font-size:22px; font-weight:400; color:var(--ink); line-height:1.1; margin-bottom:2px;}

/* 3D document stack */
.doc-stack{position:relative; width:168px; height:112px; perspective:800px; flex:0 0 168px; margin-right:2px;}
.doc-stack .sheet{position:absolute; left:26px; top:4px; width:118px; height:102px; border-radius:5px; background:#fffdf8; border:1px solid #d9d3c5; box-shadow:0 10px 24px -14px rgba(21,35,29,.45); padding:11px 10px; overflow:hidden; transition:transform .5s cubic-bezier(.2,.7,.2,1);}
.doc-stack .sheet .ln{height:2px; border-radius:2px; background:#d8d3c6; margin-bottom:5px;}
.doc-stack .sheet .ln.w60{width:60%;} .doc-stack .sheet .ln.w85{width:85%;} .doc-stack .sheet .ln.w40{width:40%;}
.doc-stack .sheet .ln.dark{background:#b9b3a4; height:3px; width:45%; margin-bottom:8px;}
.doc-stack .sheet .mark{position:absolute; right:8px; bottom:8px; width:20px; height:20px; border-radius:50%; border:1.4px solid var(--red); display:grid; place-items:center;}
.doc-stack .sheet .mark::before{content:""; width:9px; height:5px; border-left:1.5px solid var(--red); border-bottom:1.5px solid var(--red); transform:rotate(-45deg); margin-top:-2px;}
.doc-stack .sheet.s1{transform:rotateY(-20deg) rotateX(8deg) rotateZ(-7deg) translate(0,8px); animation:sheetFloat 6.5s ease-in-out infinite;}
.doc-stack .sheet.s2{transform:rotateY(-18deg) rotateX(8deg) rotateZ(2deg) translate(12px,2px) scale(.97); animation:sheetFloat2 7.5s ease-in-out infinite;}
.doc-stack .sheet.s3{transform:rotateY(-14deg) rotateX(8deg) rotateZ(10deg) translate(26px,-4px) scale(.94); animation:sheetFloat 8s ease-in-out .6s infinite;}
@keyframes sheetFloat{0%,100%{margin-top:0}50%{margin-top:-5px}}
@keyframes sheetFloat2{0%,100%{margin-top:0}50%{margin-top:-3px}}

/* ---------------- cards / audit brief ---------------- */
.st-key-audit_card{
  position:relative; background:var(--card)!important; border:1px solid var(--line)!important; border-radius:10px!important;
  box-shadow:var(--shadow-card)!important; padding:0 22px 18px!important; gap:13px!important; margin-bottom:6px;
}
.st-key-audit_card > [data-testid="stElementContainer"]:first-child{margin:0 -22px 2px!important; padding:15px 22px!important; border-bottom:1px solid var(--line);}
.st-key-audit_card > [data-testid="stElementContainer"]:first-child [data-testid="stMarkdownContainer"]{margin:0;}
.card-head{display:flex; align-items:center; justify-content:space-between; gap:12px;}
.card-head h3{font-family:var(--sans)!important; font-size:12.5px!important; font-weight:600!important; letter-spacing:.01em; display:flex; align-items:center; gap:9px; color:var(--ink); margin:0!important; padding:0!important; line-height:1.2!important;}
.card-head h3 .num{font-family:var(--mono); font-size:9.5px; color:var(--brass); font-weight:500; letter-spacing:.08em;}
.card-head .meta{font-family:var(--mono); font-size:10px; color:var(--muted-2); letter-spacing:.04em;}
.badge{color:var(--ink-2); font-size:11.5px; font-weight:600; text-align:right; padding-top:.4rem; white-space:nowrap;}
.badge::before{content:""; display:inline-block; width:5px; height:5px; border-radius:50%; background:var(--green); margin-right:6px; vertical-align:2px;}
.st-key-no_label{background:#faf8f3!important; border:1px solid var(--line)!important; border-radius:7px!important; padding:10px 13px!important;}
.st-key-no_label [data-testid="stCheckbox"]{margin:0!important;}
.st-key-audit_card [data-testid="stHorizontalBlock"]{align-items:center!important;}
.stMain [data-testid="stFileUploader"] label[data-testid="stWidgetLabel"] p{font-size:12px!important; font-weight:500!important; color:var(--ink-2)!important; line-height:1.65!important;}
.stMain [data-testid="stCheckbox"] label p{font-size:12px!important; font-weight:500!important; line-height:1.5!important;}

/* right rail */
.st-key-rail{position:relative; gap:12px!important;}
.st-key-rail > [data-testid="stElementContainer"]{margin:0!important;}
.st-key-rail [data-testid="stMarkdownContainer"]{margin-bottom:0!important;}
.st-key-rail_engine, .st-key-rail_scan{position:relative!important; display:block!important; gap:0!important;}
.rcard{display:block; padding:16px 17px; border-radius:10px; border:1px solid var(--line); background:var(--card); box-shadow:var(--shadow-card); margin:0;}
.rcard.scan{padding-bottom:44px;}
.rcard-head{display:flex; align-items:center; justify-content:space-between; margin-bottom:11px;}
.rcard-title{font-size:10px; font-family:var(--mono); letter-spacing:.14em; text-transform:uppercase; color:var(--muted); display:flex; align-items:center; gap:6px;}
.rcard-title svg{width:13px; height:13px; color:var(--moss);}
.rcard .big{font-family:var(--serif); font-size:26px; line-height:1.05; color:var(--ink); letter-spacing:-.01em;}
.rcard .big small{font-family:var(--mono); font-size:10px; color:var(--muted); font-weight:400; letter-spacing:.03em;}
.rcard .sub{font-size:10.5px; color:var(--muted); margin-top:4px; line-height:1.55;}
.kv{display:flex; justify-content:space-between; gap:10px; padding:7px 0; border-bottom:1px solid #efebe1; font-size:11px; color:var(--muted);}
.kv:last-child{border-bottom:0; padding-bottom:0;}
.kv b{color:var(--ink-2); font-weight:500; font-family:var(--mono); font-size:10.5px;}
.bar{height:3px; border-radius:3px; background:#eae5da; overflow:hidden; margin-top:10px;}
.bar i{display:block; height:100%; background:var(--forest-3); border-radius:3px;}
.st-key-p_man, .st-key-p_inb{margin:0!important; padding:0!important; width:auto!important; position:absolute!important; z-index:4;}
.st-key-p_man{top:14px; right:15px;}
.st-key-p_inb{left:17px; bottom:14px;}
.stMain .st-key-p_man button, .stMain .st-key-p_inb button{
  display:inline-flex!important; align-items:center!important; gap:3px;
  background:transparent!important; border:0!important; box-shadow:none!important;
  padding:3px 0!important; min-height:0!important; height:auto!important; width:auto!important;
  color:var(--forest-3)!important; font-family:var(--sans)!important; font-size:11px!important; font-weight:600!important; line-height:1.2!important;
  transform:none!important;
}
.stMain .st-key-p_man button p, .stMain .st-key-p_inb button p{font-size:11px!important; font-weight:600!important; color:var(--forest-3)!important; line-height:1.2!important; margin:0!important;}
.stMain .st-key-p_man button::after, .stMain .st-key-p_inb button::after{content:""; width:11px; height:11px; flex:0 0 11px; background:currentColor; -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9 6l6 6-6 6'/%3E%3C/svg%3E") center/11px 11px no-repeat; mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9 6l6 6-6 6'/%3E%3C/svg%3E") center/11px 11px no-repeat;}
.stMain .st-key-p_man button:hover, .stMain .st-key-p_inb button:hover{background:transparent!important; color:var(--forest)!important; box-shadow:none!important; transform:none!important; text-decoration:underline; text-underline-offset:2px;}

/* recents */
.section-head{display:flex; align-items:flex-end; justify-content:space-between; gap:16px; margin-bottom:0; flex-wrap:wrap;}
.section-head h3{font-family:var(--serif)!important; font-size:24px!important; font-weight:400!important; letter-spacing:-.01em; margin:0!important; padding:0!important; line-height:1.15!important;}
.section-head p{font-size:11px!important; color:var(--muted)!important; margin:3px 0 0!important; padding:0!important; line-height:1.5!important;}
.stMain .st-key-rec_all{display:flex!important; justify-content:flex-end!important; align-items:flex-end!important;}
.stMain .st-key-rec_all button{display:inline-flex!important; align-items:center!important; gap:3px; background:transparent!important; border:0!important; box-shadow:none!important; color:var(--forest-3)!important; font-size:11px!important; font-weight:600!important; padding:2px 0!important; min-height:0!important; height:auto!important; width:auto!important; transform:none!important;}
.stMain .st-key-rec_all button p{font-size:11px!important; color:var(--forest-3)!important; font-weight:600!important; line-height:1.2!important;}
.stMain .st-key-rec_all button::after{content:""; width:11px; height:11px; flex:0 0 11px; background:currentColor; -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9 6l6 6-6 6'/%3E%3C/svg%3E") center/11px 11px no-repeat; mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9 6l6 6-6 6'/%3E%3C/svg%3E") center/11px 11px no-repeat;}
.stMain .st-key-rec_all button:hover{background:transparent!important; color:var(--forest)!important; box-shadow:none!important; transform:none!important; text-decoration:underline; text-underline-offset:2px;}
.stMain .st-key-recents{background:var(--card)!important; border:1px solid var(--line)!important; border-radius:10px!important; box-shadow:var(--shadow-card)!important; padding:2px 18px!important; gap:0!important;}
.stMain .st-key-recents [data-testid="stVerticalBlock"]{gap:0!important;}
.stMain .st-key-recents [data-testid="stHorizontalBlock"]{align-items:center!important; border-bottom:1px solid #ebe7dd!important; gap:8px!important; min-height:46px;}
.stMain .st-key-recents > div:last-child [data-testid="stHorizontalBlock"]{border-bottom:0!important;}
.stMain .st-key-recents [data-testid="stMarkdownContainer"]{margin-bottom:0!important;}
.stMain .st-key-recents button{background:transparent!important; border:0!important; box-shadow:none!important; padding:8px 0!important; min-height:0!important; height:auto!important; justify-content:flex-start!important; text-align:left!important; color:var(--ink)!important; font-size:12.5px!important; font-weight:600!important; transform:none!important;}
.stMain .st-key-recents button > div{justify-content:flex-start!important; text-align:left!important; width:100%!important;}
.stMain .st-key-recents button:hover{color:var(--forest-3)!important; background:transparent!important; box-shadow:none!important; transform:none!important; text-decoration:underline; text-underline-offset:3px;}
.stMain .st-key-recents button p{font-weight:600!important; text-align:left!important; font-size:12.5px!important; color:inherit!important; line-height:1.35!important;}
.stMain .st-key-recents .ago{color:var(--muted-2); font-family:var(--mono); font-size:10px; text-align:right; padding-top:10px;}
.psec{font-family:var(--mono); font-size:9px; letter-spacing:.16em; text-transform:uppercase; color:var(--brass); margin:20px 0 6px;}

/* ---------------- Streamlit widgets ---------------- */
.stMain [data-testid="stBaseButton-primary"], .stMain [data-testid="stBaseButton-primaryFormSubmit"]{
  background:var(--forest-2)!important; border:1px solid var(--forest-2)!important; color:#f3f0e6!important;
  border-radius:7px!important; font-family:var(--sans)!important; font-weight:600!important; font-size:12.5px!important;
  padding:10px 18px!important; min-height:0!important; box-shadow:0 10px 22px -14px rgba(14,43,33,.85)!important;
  transition:transform .18s ease,background .18s ease,box-shadow .18s ease;
}
.stMain [data-testid="stBaseButton-primary"]:hover, .stMain [data-testid="stBaseButton-primaryFormSubmit"]:hover{background:var(--forest)!important; border-color:var(--forest)!important; transform:translateY(-1px);}
.stMain [data-testid="stBaseButton-primary"] p, .stMain [data-testid="stBaseButton-primaryFormSubmit"] p{color:#f3f0e6!important; font-weight:600!important; font-size:12.5px!important;}
.stMain [data-testid="stBaseButton-primary"]:disabled, .stMain [data-testid="stBaseButton-primaryFormSubmit"]:disabled{opacity:.55!important;}
.stMain [data-testid="stBaseButton-secondary"], .stMain [data-testid="stBaseButton-secondaryFormSubmit"]{
  background:#fffdf8!important; border:1px solid var(--line-2)!important; color:var(--ink)!important;
  border-radius:7px!important; font-family:var(--sans)!important; font-weight:600!important; font-size:12px!important;
  padding:9px 16px!important; min-height:0!important; box-shadow:none!important; transition:all .18s ease;
}
.stMain [data-testid="stBaseButton-secondary"]:hover, .stMain [data-testid="stBaseButton-secondaryFormSubmit"]:hover{border-color:#b3ac9e!important; transform:translateY(-1px); box-shadow:0 8px 18px -12px rgba(21,35,29,.4)!important;}
.stMain [data-testid="stBaseButton-secondary"] p, .stMain [data-testid="stBaseButton-secondaryFormSubmit"] p{color:var(--ink)!important; font-weight:600!important; font-size:12px!important;}
.stMain [data-testid="stDownloadButton"] button{background:#fffdf8!important; border:1px solid var(--line-2)!important; color:var(--ink)!important; border-radius:7px!important; font-size:12px!important; font-weight:600!important; min-height:0!important; padding:9px 16px!important; box-shadow:none!important;}
.stMain [data-testid="stDownloadButton"] button p{font-size:12px!important; font-weight:600!important; color:var(--ink)!important;}
.stApp [data-testid="stTextInputRootElement"]{background:#fffdf9!important; border:1px solid var(--line-2)!important; border-radius:7px!important; box-shadow:none!important; min-height:40px;}
.stApp [data-testid="stTextInputRootElement"]:focus-within{border-color:var(--forest-3)!important; box-shadow:0 0 0 3px rgba(29,84,64,.12)!important;}
.stApp [data-testid="stTextInputField"]{color:var(--ink)!important; font-size:13px!important; padding:9px 12px!important; background:transparent!important; font-family:var(--sans)!important;}
.stApp [data-testid="stTextInputField"]::placeholder, .stApp textarea::placeholder{color:#a6a79f!important;}
.stApp [data-testid="stTextArea"] textarea{background:#fffdf9!important; border:1px solid var(--line-2)!important; border-radius:7px!important; color:var(--ink)!important; font-size:13px!important; font-family:var(--sans)!important; padding:10px 12px!important; box-shadow:none!important;}
.stApp [data-testid="stTextArea"] textarea:focus{border-color:var(--forest-3)!important; box-shadow:0 0 0 3px rgba(29,84,64,.12)!important;}
.stApp [data-testid="stWidgetLabel"] p{font-family:var(--sans)!important; font-size:11.5px!important; font-weight:600!important; color:var(--ink-2)!important; letter-spacing:.01em;}
.stApp [data-testid="stDateInput"] [data-baseweb="input"]{background:#fffdf9!important; border:1px solid var(--line-2)!important; border-radius:7px!important; box-shadow:none!important;}
.stApp [data-baseweb="select"] > div{background:#fffdf9!important; border-color:var(--line-2)!important; border-radius:7px!important; font-size:12px!important; min-height:38px;}
.stApp [data-baseweb="select"] > div *{font-size:12px!important;}
.stApp [data-testid="stCheckbox"] label p{font-size:12px!important; color:var(--ink-2)!important; line-height:1.45!important;}
.stApp [data-testid="stFileUploaderDropzone"]{background:#faf8f3!important; border:1px dashed #bdb6a6!important; border-radius:9px!important; padding:18px 16px!important; transition:border-color .2s,background .2s; cursor:pointer;}
.stApp [data-testid="stFileUploaderDropzone"]:hover{border-color:var(--forest-3)!important; background:#f5f7f2!important;}
.stApp [data-testid="stFileUploaderDropzone"] span{font-size:11.5px!important; color:var(--muted)!important;}
.stApp [data-testid="stFileUploaderDropzone"] small{font-size:10.5px!important; color:var(--muted-2)!important;}
.stApp [data-testid="stFileUploaderDropzone"] button{background:#fffdf8!important; border:1px solid var(--line-2)!important; border-radius:7px!important; color:var(--ink)!important; font-size:11.5px!important; font-weight:600!important; padding:7px 12px!important; min-height:0!important; box-shadow:none!important;}
.stApp [data-testid="stFileUploaderDropzone"] button p{color:var(--ink)!important; font-size:11.5px!important; font-weight:600!important;}
.stApp [data-testid="stFileUploader"] section[data-testid="stFileUploaderDropzone"] + div span{font-size:10.5px!important;}
.stApp [data-testid="stExpander"]{border:1px solid var(--line)!important; border-radius:8px!important; background:#faf8f3!important; box-shadow:none!important; overflow:hidden;}
.stApp [data-testid="stExpander"] summary{padding:10px 13px!important; font-size:12px!important; font-weight:500!important; color:var(--ink-2)!important; min-height:0!important;}
.stApp [data-testid="stExpander"] summary p{font-size:12px!important; font-weight:500!important; color:var(--ink-2)!important;}
.stMain [data-testid="stForm"]{border:1px solid var(--line)!important; border-radius:10px!important; background:var(--card)!important; padding:18px 20px!important; box-shadow:var(--shadow-card)!important;}
.stApp [data-baseweb="tab-list"]{gap:22px!important; border-bottom:1px solid var(--line)!important; margin-bottom:16px;}
.stApp [data-baseweb="tab"]{background:transparent!important; padding:9px 0!important; font-size:12px!important; font-weight:500!important; color:var(--muted)!important;}
.stApp [data-baseweb="tab"] p{font-size:12px!important; font-weight:500!important; color:inherit!important;}
.stApp [data-baseweb="tab"][aria-selected="true"]{color:var(--ink)!important; font-weight:600!important;}
.stApp [data-baseweb="tab"][aria-selected="true"] p{font-weight:600!important;}
.stApp [data-baseweb="tab-highlight"]{background:var(--forest-3)!important; height:2px!important;}
.stApp [data-baseweb="tab-border"]{display:none!important;}
.stApp [data-testid="stDataFrame"]{border:1px solid var(--line)!important; border-radius:10px!important; overflow:hidden; box-shadow:var(--shadow-card); background:var(--card);}
.stApp [data-testid="stAlert"]{border-radius:8px!important; font-size:12px!important;}
.stApp [data-testid="stAlert"] p{font-size:12px!important; line-height:1.6!important;}
.stApp hr{border-color:var(--line)!important;}
.stMain [data-testid="stImage"] img{border-radius:8px; border:1px solid var(--line);}

/* ---------------- splash ---------------- */
.fassi-splash{
  position:fixed; inset:0; z-index:500; display:flex; flex-direction:column; justify-content:space-between;
  padding:40px clamp(28px,4vw,64px) 30px; color:#e9e4d5; overflow:hidden;
  background:
    radial-gradient(900px 620px at 78% 42%,rgba(38,94,73,.55) 0%,transparent 68%),
    radial-gradient(700px 500px at 12% 100%,rgba(169,132,72,.14) 0%,transparent 70%),
    linear-gradient(160deg,#0b221a 0%,#0d251d 55%,#091a14 100%);
  animation:fadeIn .5s ease both;
}
.fassi-splash::before{content:""; position:absolute; inset:0; opacity:.35; pointer-events:none; mix-blend-mode:overlay;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.22'/%3E%3C/svg%3E");}
.fassi-splash::after{content:""; position:absolute; inset:26px; border:1px solid rgba(201,169,106,.18); pointer-events:none;}
.fassi-splash .splash-top,.fassi-splash .splash-bottom{position:relative; z-index:2; display:flex; align-items:center; justify-content:space-between; gap:20px;}
.fassi-splash .splash-top .mark{display:flex; align-items:center; gap:11px; font-family:var(--serif); font-size:19px; letter-spacing:.01em; color:#f0ecdf;}
.fassi-splash .splash-top .mark i{display:block; width:26px; height:26px; border:1px solid var(--brass-2); border-radius:50%; position:relative;}
.fassi-splash .splash-top .mark i::before{content:""; position:absolute; left:7px; top:6px; width:10px; height:6px; border-left:1.6px solid var(--brass-2); border-bottom:1.6px solid var(--brass-2); transform:rotate(-45deg);}
.fassi-splash .splash-top .meta{font-family:var(--mono); font-size:10.5px; letter-spacing:.14em; text-transform:uppercase; color:rgba(233,228,213,.55);}
.fassi-splash .splash-body{position:relative; z-index:2; flex:1; display:flex; align-items:center; justify-content:space-between; gap:48px; padding:20px 0;}
.fassi-splash .splash-copy{max-width:620px; padding-bottom:92px;}
.fassi-splash .splash-kicker{display:flex; align-items:center; gap:12px; font-family:var(--mono); font-size:10.5px; letter-spacing:.2em; text-transform:uppercase; color:var(--brass-2); margin-bottom:24px;}
.fassi-splash .splash-kicker::before{content:""; width:34px; height:1px; background:var(--brass-2); opacity:.7;}
.fassi-splash h1{font-family:var(--serif); font-weight:400; font-size:clamp(46px,6.4vw,86px); line-height:1.0; letter-spacing:-.022em; color:#f4f0e3; margin:0; padding:0;}
.fassi-splash h1 em{font-style:italic; color:var(--brass-2); font-weight:400;}
.fassi-splash p{margin:26px 0 0; max-width:470px; font-size:14.5px; line-height:1.75; color:rgba(233,228,213,.72);}
.fassi-splash .splash-hint{font-family:var(--mono); font-size:10.5px; letter-spacing:.08em; color:rgba(233,228,213,.45);}
.fassi-splash .splash-seal-wrap{flex:0 0 320px; width:320px; height:320px; perspective:1000px; display:grid; place-items:center;}
.fassi-splash .seal{position:relative; width:268px; height:268px; transform-style:preserve-3d; transform:rotateX(14deg) rotateY(-18deg); animation:sealFloat 7s ease-in-out infinite;}
@keyframes sealFloat{0%,100%{transform:rotateX(14deg) rotateY(-18deg) translateY(0)}50%{transform:rotateX(9deg) rotateY(-11deg) translateY(-9px)}}
.fassi-splash .seal .face{position:absolute; inset:0; border-radius:50%; background:radial-gradient(circle at 36% 30%,#1a4434 0%,#0f2b21 52%,#0a1d16 100%); border:1px solid rgba(201,169,106,.42); box-shadow:0 40px 70px -30px rgba(0,0,0,.85),inset 0 2px 1px rgba(255,255,255,.07),inset 0 -18px 34px rgba(0,0,0,.45),0 0 0 7px rgba(10,26,20,.55),0 0 0 8px rgba(201,169,106,.18);}
.fassi-splash .seal .rim{position:absolute; inset:15px; border-radius:50%; border:1px solid rgba(201,169,106,.4); box-shadow:inset 0 0 0 4px rgba(9,24,18,.55),inset 0 0 0 5px rgba(201,169,106,.16);}
.fassi-splash .seal .engrave{position:absolute; inset:-18px; animation:sealSpin 90s linear infinite;}
@keyframes sealSpin{to{transform:rotate(360deg)}}
.fassi-splash .seal .engrave text{font-family:var(--mono); font-size:8.4px; letter-spacing:2.15px; fill:rgba(201,169,106,.7); text-transform:uppercase;}
.fassi-splash .seal .core{position:absolute; inset:72px; border-radius:50%; display:grid; place-items:center; background:radial-gradient(circle at 40% 30%,#f0e7d0 0%,#c5a468 42%,#8e6b35 100%); box-shadow:0 14px 28px -10px rgba(0,0,0,.7),inset 0 1px 1px rgba(255,255,255,.55),inset 0 -6px 12px rgba(80,52,15,.5); transform:translateZ(26px);}
.fassi-splash .seal .core svg{width:58px; height:58px; filter:drop-shadow(0 2px 1px rgba(70,45,10,.35));}
.fassi-splash .seal-stand{position:absolute; bottom:6px; left:50%; width:190px; height:26px; transform:translateX(-50%); border-radius:50%; background:radial-gradient(ellipse,rgba(0,0,0,.55),transparent 70%); filter:blur(4px);}
.fassi-splash .splash-bottom{font-family:var(--mono); font-size:10.5px; letter-spacing:.1em; color:rgba(233,228,213,.42);}
.fassi-splash .splash-bottom b{color:rgba(233,228,213,.72); font-weight:500;}
.st-key-splash_btn{position:fixed!important; z-index:520!important; left:clamp(28px,4vw,64px)!important; bottom:clamp(118px,18vh,180px)!important; margin:0!important;}
.stMain .st-key-splash_btn button{
  display:inline-flex!important; align-items:center; gap:12px; padding:15px 26px!important; border:1px solid rgba(233,228,213,.28)!important; border-radius:6px!important;
  background:#eee9da!important; color:#12241c!important; font-weight:600!important; font-size:13px!important; letter-spacing:.02em!important; min-height:0!important;
  box-shadow:0 14px 34px -18px rgba(0,0,0,.75)!important; transition:transform .25s ease,background .25s ease,box-shadow .25s ease;
}
.stMain .st-key-splash_btn button:hover{background:#f7f3e8!important; transform:translateY(-2px); box-shadow:0 20px 40px -18px rgba(0,0,0,.85)!important;}
.stMain .st-key-splash_btn button p{color:#12241c!important; font-size:13px!important; font-weight:600!important;}
.stMain .st-key-splash_btn button p::after{content:"  →"!important;}

/* ---------------- login ---------------- */
body:has(.fassi-login-left){overflow:hidden!important;}
body:has(.fassi-login-left) [data-testid="stMain"]{overflow:hidden!important;}
body:has(.fassi-login-left) .stMainBlockContainer{max-width:none!important;}
.fassi-login-left{
  position:fixed; left:0; top:0; bottom:0; width:var(--login-left); z-index:90; overflow:hidden;
  display:flex; flex-direction:column; justify-content:space-between;
  padding:32px clamp(24px,3.2vw,46px) 26px; color:#e9e4d5;
  background:
    radial-gradient(640px 480px at 82% 10%,rgba(38,94,73,.5) 0%,transparent 68%),
    radial-gradient(560px 420px at 0% 100%,rgba(169,132,72,.16) 0%,transparent 70%),
    linear-gradient(165deg,#0b221a 0%,#0d261d 55%,#091a14 100%);
  animation:fadeIn .45s ease both;
}
.fassi-login-left::before{content:""; position:absolute; inset:0; opacity:.32; pointer-events:none; mix-blend-mode:overlay;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.22'/%3E%3C/svg%3E");}
.fassi-login-left::after{content:""; position:absolute; inset:18px; border:1px solid rgba(201,169,106,.16); pointer-events:none;}
.fassi-login-left .ll-top{position:relative; z-index:2; display:flex; align-items:center; justify-content:space-between; gap:14px; animation:riseIn .7s cubic-bezier(.2,.7,.2,1) both;}
.fassi-login-left .ll-mark{display:flex; align-items:center; gap:11px; font-family:var(--serif); font-size:19px; letter-spacing:.01em; color:#f0ecdf;}
.fassi-login-left .ll-mark i{display:block; width:26px; height:26px; border:1px solid var(--brass-2); border-radius:50%; position:relative;}
.fassi-login-left .ll-mark i::before{content:""; position:absolute; left:7px; top:6px; width:10px; height:6px; border-left:1.6px solid var(--brass-2); border-bottom:1.6px solid var(--brass-2); transform:rotate(-45deg);}
.fassi-login-left .ll-meta{font-family:var(--mono); font-size:9px; letter-spacing:.12em; text-transform:uppercase; color:rgba(233,228,213,.5); white-space:nowrap;}
.fassi-login-left .ll-body{position:relative; z-index:2; max-width:430px; padding:10px 0; animation:riseIn .7s cubic-bezier(.2,.7,.2,1) .08s both;}
.fassi-login-left .ll-kicker{display:flex; align-items:center; gap:12px; font-family:var(--mono); font-size:10px; letter-spacing:.2em; text-transform:uppercase; color:var(--brass-2); margin-bottom:18px;}
.fassi-login-left .ll-kicker::before{content:""; width:30px; height:1px; background:var(--brass-2); opacity:.7;}
.fassi-login-left h2{font-family:var(--serif); font-weight:400; font-size:clamp(32px,3.8vw,48px); line-height:1.05; letter-spacing:-.02em; color:#f4f0e3; margin:0; padding:0;}
.fassi-login-left h2 em{font-style:italic; color:var(--brass-2);}
.fassi-login-left p{margin:18px 0 0; font-size:12.5px; line-height:1.75; color:rgba(233,228,213,.7); max-width:360px;}
.fassi-login-left .ll-facts{list-style:none; margin:22px 0 0; padding:0; display:flex; gap:22px; flex-wrap:wrap;}
.fassi-login-left .ll-facts li{font-family:var(--mono); font-size:9px; letter-spacing:.08em; text-transform:uppercase; color:rgba(233,228,213,.48);}
.fassi-login-left .ll-facts b{display:block; font-family:var(--serif); font-size:21px; font-weight:400; letter-spacing:0; text-transform:none; color:#e9e4d5; margin-bottom:2px;}
.fassi-login-left .ll-credit{margin-top:20px; padding-top:14px; border-top:1px solid rgba(201,169,106,.2); font-size:11px; line-height:1.7; color:rgba(233,228,213,.62); max-width:370px;}
.fassi-login-left .ll-credit .lc-firm{display:block; font-family:var(--mono); font-size:8.5px; letter-spacing:.14em; text-transform:uppercase; color:var(--brass-2); margin-bottom:6px;}
.fassi-login-left .ll-foot{position:relative; z-index:2; font-family:var(--mono); font-size:9px; letter-spacing:.08em; text-transform:uppercase; color:rgba(233,228,213,.4); animation:riseIn .7s cubic-bezier(.2,.7,.2,1) .2s both;}
.fassi-login-left .ll-watermark{position:absolute; right:-96px; bottom:-96px; width:330px; height:330px; opacity:.55; pointer-events:none; z-index:1;}
.fassi-login-left .lw-ring{position:absolute; inset:0; border-radius:50%; border:1px solid rgba(201,169,106,.3);}
.fassi-login-left .lw-ring.r2{inset:22px; border-style:dashed; border-color:rgba(201,169,106,.24); animation:sealSpin 80s linear infinite;}
.fassi-login-left .lw-ring.r3{inset:58px; border-color:rgba(201,169,106,.2);}
.fassi-login-left .lw-core{position:absolute; inset:94px; border-radius:50%; border:1px solid rgba(201,169,106,.4); display:grid; place-items:center; background:radial-gradient(circle at 36% 30%,rgba(29,74,56,.9),rgba(9,24,18,.9)); box-shadow:0 24px 50px -20px rgba(0,0,0,.7),inset 0 0 0 5px rgba(9,24,18,.4);}
.fassi-login-left .lw-core svg{width:54px; height:54px; opacity:.85;}
.fassi-login-right-top{position:fixed; z-index:91; top:24px; left:calc(var(--login-left) + clamp(22px,3.4vw,50px)); right:clamp(22px,3.4vw,50px); display:flex; align-items:center; justify-content:space-between; gap:14px; font-family:var(--mono); font-size:9px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted-2); animation:riseIn .6s cubic-bezier(.2,.7,.2,1) both;}
.fassi-login-right-foot{position:fixed; z-index:91; bottom:20px; left:calc(var(--login-left) + clamp(22px,3.4vw,50px)); right:clamp(22px,3.4vw,50px); display:flex; justify-content:space-between; gap:12px; font-family:var(--mono); font-size:8.5px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted-2); animation:riseIn .6s cubic-bezier(.2,.7,.2,1) .18s both;}
body:has(.fassi-login-left) .st-key-login_card{
  position:fixed!important; z-index:92!important; top:50%!important; left:calc(var(--login-left) + (100vw - var(--login-left)) / 2)!important;
  transform:translate(-50%,-50%)!important; width:min(392px, calc(100vw - var(--login-left) - 44px))!important;
  max-height:92vh; overflow:auto; background:var(--card)!important; border:1px solid var(--line)!important; border-radius:14px!important;
  padding:28px 28px 22px!important; box-shadow:var(--shadow-card)!important; gap:0!important;
  animation:loginCardIn .65s cubic-bezier(.2,.7,.2,1) .1s both;
}
@keyframes loginCardIn{from{opacity:0; translate:0 10px}to{opacity:1; translate:0 0}}
body:has(.fassi-login-left) .st-key-login_card::before{content:""; position:absolute; left:28px; right:28px; top:0; height:2px; border-radius:2px; background:linear-gradient(90deg,var(--brass),transparent 72%); opacity:.8;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stForm"]{border:0!important; border-radius:0!important; background:transparent!important; padding:0!important; box-shadow:none!important;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stVerticalBlock"]{gap:11px!important;}
body:has(.fassi-login-left) .st-key-login_card .stMarkdown{width:100%;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stMarkdownContainer"]{width:100%;}
.login-eyebrow{font-family:var(--mono); font-size:9px; letter-spacing:.2em; text-transform:uppercase; color:var(--brass); margin-bottom:8px;}
.login-h2{font-family:var(--serif)!important; font-weight:400!important; font-size:32px!important; line-height:1.05!important; letter-spacing:-.015em!important; color:var(--ink)!important; margin:0!important; padding:0!important;}
.login-h2 em{font-style:italic; color:var(--forest-3);}
.login-sub{font-size:11.5px; line-height:1.6; color:var(--muted); margin:8px 0 16px;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stTextInputRootElement"]{background:#fffdf8!important; min-height:42px;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stWidgetLabel"] p{font-size:11px!important;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stTextInputField"]{padding:10px 13px!important;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stTextInputField"]:disabled{opacity:.65; background:#f5f2ea!important; cursor:progress;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stTextInputRootElement"] button{color:var(--muted)!important;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stCheckbox"]{margin:-2px 0 2px;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stCheckbox"] label p{font-size:11px!important; color:var(--muted)!important;}
.login-err{display:flex; align-items:center; gap:7px; padding:8px 10px; border:1px solid #e2c1bc; border-radius:7px; background:var(--red-bg); color:var(--red); font-size:10.5px; line-height:1.4;}
.login-err::before{content:"!"; display:inline-grid; place-items:center; width:13px; height:13px; flex:0 0 13px; border:1.5px solid currentColor; border-radius:50%; font-size:9px; font-weight:700;}
.st-key-login_card:has(.login-err){animation:loginCardIn .4s cubic-bezier(.2,.7,.2,1) both, shake .36s cubic-bezier(.36,.07,.19,.97) .05s;}
@keyframes shake{10%,90%{translate:-1px 0}20%,80%{translate:2px 0}30%,50%,70%{translate:-3px 0}40%,60%{translate:3px 0}}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stFormSubmitButton"] button{
  width:100%; height:44px; min-height:44px; display:flex!important; align-items:center; justify-content:center; gap:9px;
  border:1px solid var(--forest-2)!important; border-radius:8px!important; background:var(--forest-2)!important; color:#f3f0e6!important;
  font-size:12.5px!important; font-weight:600!important; letter-spacing:.01em; box-shadow:0 10px 22px -14px rgba(14,43,33,.85)!important;
  margin-top:2px; transition:background .2s,transform .2s,box-shadow .2s;
}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stFormSubmitButton"] button:hover{background:var(--forest)!important; transform:translateY(-1px);}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stFormSubmitButton"] button p{color:#f3f0e6!important; font-size:12.5px!important; font-weight:600!important;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stFormSubmitButton"] button::after{content:"→"; font-size:13px; transition:transform .2s;}
body:has(.fassi-login-left) .st-key-login_card [data-testid="stFormSubmitButton"] button:hover::after{transform:translateX(3px);}
.st-key-login_card.verifying [data-testid="stFormSubmitButton"] button{background:var(--forest-3)!important; border-color:var(--forest-3)!important; opacity:.92!important; cursor:progress; pointer-events:none;}
.st-key-login_card.verifying [data-testid="stFormSubmitButton"] button::after{content:""; width:14px; height:14px; border:2px solid rgba(243,240,230,.28); border-top-color:#f3f0e6; border-radius:50%; animation:sealSpin .7s linear infinite;}
.st-key-login_card.verifying input{opacity:.65; pointer-events:none;}
.login-secure{display:flex; align-items:center; justify-content:center; gap:6px; margin-top:2px; padding-top:12px; border-top:1px solid #efebe1; font-family:var(--mono); font-size:8.5px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted-2);}
.login-secure svg{width:10px; height:10px;}

/* ---------------- grant overlay ---------------- */
.grant{position:fixed; inset:0; z-index:1000; pointer-events:none; display:grid; place-items:center; animation:grantEnd 0s linear 2.75s forwards;}
@keyframes grantEnd{to{visibility:hidden; opacity:0;}}
.grant .curtain{position:fixed; top:0; bottom:0; width:50.5%;}
.grant .curtain-l{left:0; background:linear-gradient(160deg,#0b221a 0%,#0d251d 55%,#091a14 100%); animation:curtainL .95s cubic-bezier(.76,0,.24,1) 1.15s forwards;}
.grant .curtain-r{right:0; background:linear-gradient(180deg,#f4f2ec,#ece9e0); animation:curtainR .95s cubic-bezier(.76,0,.24,1) 1.15s forwards;}
@keyframes curtainL{to{transform:translateX(-102%);}}
@keyframes curtainR{to{transform:translateX(102%);}}
.grant .grant-veil{position:fixed; inset:0; opacity:0; background:radial-gradient(circle at 50% 50%,rgba(5,16,12,.5),rgba(5,16,12,.2) 55%,rgba(5,16,12,.58) 100%); animation:veilIn .45s ease forwards, veilOut .45s ease 1.12s forwards;}
@keyframes veilIn{to{opacity:1;}}
@keyframes veilOut{from{opacity:1;}to{opacity:0;}}
.grant-box{position:relative; z-index:2; display:grid; place-items:center; animation:grantBoxOut .35s ease 1.1s forwards;}
@keyframes grantBoxOut{to{opacity:0; transform:scale(1.08);}}
.grant-seal{position:relative; width:128px; height:128px; border-radius:50%; display:grid; place-items:center; opacity:0; transform:scale(2.2) rotate(-12deg); background:radial-gradient(circle at 36% 30%,#214f3c 0%,#0f2b21 55%,#081a13 100%); border:1px solid rgba(201,169,106,.78); box-shadow:0 30px 60px -18px rgba(0,0,0,.85),inset 0 0 0 6px rgba(9,24,18,.55),inset 0 0 0 7px rgba(201,169,106,.34); animation:stampIn .58s cubic-bezier(.2,1.25,.3,1) .12s forwards;}
.grant-seal svg{width:50px; height:50px; color:#d9bc80;}
@keyframes stampIn{0%{opacity:0; transform:scale(2.2) rotate(-12deg);}62%{opacity:1; transform:scale(.93) rotate(0deg);}82%{transform:scale(1.035);}100%{opacity:1; transform:scale(1);}}
.grant-label{position:absolute; top:calc(100% + 16px); left:50%; transform:translateX(-50%); white-space:nowrap; font-family:var(--mono); font-size:10px; letter-spacing:.26em; text-transform:uppercase; color:#f4ecd8; text-shadow:0 2px 12px rgba(0,0,0,.6); opacity:0; animation:labelIn .5s ease .46s forwards;}
@keyframes labelIn{from{opacity:0; transform:translate(-50%,6px);}to{opacity:1; transform:translate(-50%,0);}}
.grant-ripple{position:absolute; width:128px; height:128px; border-radius:50%; border:1px solid rgba(201,169,106,.55); opacity:0; animation:ripple .9s cubic-bezier(.2,.7,.2,1) .42s forwards;}
.grant-ripple.r2{animation-delay:.64s;}
@keyframes ripple{0%{opacity:.7; transform:scale(1);}100%{opacity:0; transform:scale(2.35);}}
@keyframes riseIn{from{opacity:0; transform:translateY(8px);}to{opacity:1; transform:none;}}
@keyframes fadeIn{from{opacity:0;}to{opacity:1;}}
@keyframes appRise{from{opacity:0; transform:translateY(10px);}to{opacity:1; transform:none;}}
@keyframes pageIn{from{opacity:0; transform:translateY(8px);}to{opacity:1; transform:none;}}

/* entrance cascade after unlock */
.stApp:has(.grant) [data-testid="stSidebar"] .side-brand{animation:riseIn .55s cubic-bezier(.2,.7,.2,1) 1.32s both;}
.stApp:has(.grant) [data-testid="stSidebar"] .st-key-menu{animation:riseIn .55s cubic-bezier(.2,.7,.2,1) 1.42s both;}
.stApp:has(.grant) [data-testid="stSidebar"] .side-cap{animation:riseIn .55s cubic-bezier(.2,.7,.2,1) 1.5s both;}
.stApp:has(.grant) [data-testid="stSidebar"] .st-key-nav_about{animation:riseIn .55s cubic-bezier(.2,.7,.2,1) 1.56s both;}
.stApp:has(.grant) [data-testid="stSidebar"] .side-bottom{animation:riseIn .55s cubic-bezier(.2,.7,.2,1) 1.64s both;}
.stApp:has(.grant) [data-testid="stSidebar"] .st-key-logout{animation:riseIn .55s cubic-bezier(.2,.7,.2,1) 1.72s both;}
.stApp:has(.grant) .st-key-topbar{animation:riseIn .55s cubic-bezier(.2,.7,.2,1) 1.3s both;}
.stApp:has(.grant) .page-head{animation:appRise .65s cubic-bezier(.2,.7,.2,1) 1.38s both;}
.stApp:has(.grant) .st-key-audit_card{animation:appRise .65s cubic-bezier(.2,.7,.2,1) 1.5s both;}
.stApp:has(.grant) .st-key-rail{animation:appRise .65s cubic-bezier(.2,.7,.2,1) 1.62s both;}

/* ---------------- About the practice ---------------- */
.about-head{padding-bottom:16px; margin-bottom:18px; border-bottom:1px solid var(--line); padding-right:36px;}
.about-head h2{font-family:var(--serif)!important; font-weight:400!important; font-size:clamp(30px,4vw,42px)!important; line-height:1.03!important; letter-spacing:-.018em!important; color:var(--ink)!important; margin:6px 0 0!important; padding:0!important;}
.about-head h2 em{font-style:italic; color:var(--forest-3);}
.about-lede{font-family:var(--mono); font-size:9.5px; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); margin-top:10px;}
.about-grid{display:grid; grid-template-columns:1.15fr .85fr; gap:clamp(22px,3vw,40px);}
.founder-top{display:flex; align-items:center; gap:14px;}
.founder-avatar{width:54px; height:54px; flex:0 0 54px; border-radius:50%; display:grid; place-items:center; font-family:var(--serif); font-size:21px; color:#f1ede0; background:radial-gradient(circle at 35% 30%,#1a4434,#0b2118); border:1px solid rgba(201,169,106,.55); box-shadow:inset 0 0 0 3px rgba(9,24,18,.5),0 10px 20px -10px rgba(7,18,13,.5);}
.founder-name{font-family:var(--serif); font-size:23px; line-height:1.05; color:var(--ink);}
.founder-role{font-size:10.5px; color:var(--muted); margin-top:4px;}
.about-founder p{font-size:12px; line-height:1.8; color:var(--ink-2); margin-top:12px;}
.about-founder p em{font-style:italic; color:var(--forest-3);}
.about-block{margin-bottom:16px;}
.about-block:last-child{margin-bottom:0;}
.ab-title{font-family:var(--mono); font-size:9px; letter-spacing:.16em; text-transform:uppercase; color:var(--brass); margin-bottom:8px;}
.ab-list{list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:6px;}
.ab-list li{position:relative; padding-left:14px; font-size:11.5px; line-height:1.5; color:var(--ink-2);}
.ab-list li::before{content:""; position:absolute; left:1px; top:6px; width:5px; height:5px; border:1px solid var(--brass); transform:rotate(45deg);}
.about-side .kv{font-size:11px; padding:6px 0; border-bottom:1px solid #efebe1;}
.about-addr{font-size:11.5px; line-height:1.75; color:var(--ink-2);}
.about-addr span{font-family:var(--mono); font-size:9.5px; letter-spacing:.04em; color:var(--muted);}
.about-foot{display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; margin-top:22px; padding-top:13px; border-top:1px solid var(--line); font-family:var(--mono); font-size:8.5px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted-2);}
[data-testid="stDialog"]{padding:20px 0!important;}
[data-testid="stDialog"] > div{width:min(920px,calc(100vw - 32px))!important; max-width:920px!important; background:transparent!important; overflow:visible!important;}
[data-testid="stDialog"] section[role="dialog"]{width:100%!important; max-width:920px!important; max-height:calc(100vh - 40px)!important; overflow-y:auto!important; background:var(--card)!important; border:1px solid var(--line)!important; border-radius:14px!important; box-shadow:0 40px 90px -30px rgba(7,18,13,.65)!important; padding:0!important;}
[data-testid="stDialog"] section[role="dialog"] > h2{display:none!important;}
[data-testid="stDialog"] section[role="dialog"] > div:last-child{padding:26px clamp(20px,3vw,36px) 22px!important;}
[data-testid="stDialog"] button[aria-label="Close"]{position:absolute!important; top:16px!important; right:16px!important; z-index:5; color:var(--muted)!important; background:transparent!important;}
[data-testid="stDialog"] button[aria-label="Close"]:hover{color:var(--ink)!important; background:#f1efe8!important;}

/* ---------------- responsive ---------------- */
@media(max-width:1280px){
  .fassi-splash .splash-seal-wrap{flex-basis:250px; width:250px; height:250px;}
  .fassi-splash .seal{width:224px; height:224px;}
  .fassi-splash .seal .core{inset:60px;}
  .fassi-splash .seal .core svg{width:48px; height:48px;}
}
@media(max-width:1020px){
  .fassi-splash .splash-body{gap:26px;}
  .fassi-splash .splash-seal-wrap{flex-basis:200px; width:200px; height:200px;}
  .fassi-splash .seal{width:184px; height:184px;}
  .fassi-splash .seal .core{inset:50px;}
  .fassi-splash .seal .core svg{width:40px; height:40px;}
  .fassi-splash .seal .engrave text{font-size:11px; letter-spacing:2.7px;}
  .doc-stack{display:none;}
}
@media(max-width:900px){
  :root{--login-left:max(280px,40vw);}
  .fassi-login-left{padding:26px 22px 22px;}
  .fassi-login-left::after{inset:12px;}
  .fassi-login-left .ll-watermark{display:none;}
  body:has(.fassi-login-left) .st-key-login_card{padding:24px 22px 20px!important;}
  .about-grid{grid-template-columns:1fr;}
}
@media(max-width:760px){
  .fassi-splash{padding:26px 22px 20px;}
  .fassi-splash .splash-top .meta{display:none;}
  .fassi-splash h1{font-size:42px;}
  .fassi-splash p{font-size:13px;}
  .fassi-splash .splash-seal-wrap{display:none;}
  .fassi-splash .splash-body{justify-content:flex-start;}
  .st-key-splash_btn{bottom:92px!important;}
  .fassi-login-left, .fassi-login-right-top, .fassi-login-right-foot{display:none!important;}
  body:has(.fassi-login-left) .st-key-login_card{left:50%!important; width:min(420px, calc(100vw - 32px))!important;}
  .page-head h1{font-size:32px;}
  .head-meta{gap:18px;}
}
</style>
"""

SEAL_SVG = ('<svg viewBox="0 0 64 64" fill="none"><path d="M32 9 52 16v15c0 12-8 20-20 24-12-4-20-12-20-24V16L32 9Z" '
            'stroke="#c9a96a" stroke-width="2.2"/><path d="M23 32.5 29.5 39 42 24" stroke="#c9a96a" stroke-width="3" '
            'stroke-linecap="round" stroke-linejoin="round"/></svg>')
SEAL_BRASS = ('<svg viewBox="0 0 64 64" fill="none"><path d="M32 9 52 16v15c0 12-8 20-20 24-12-4-20-12-20-24V16L32 9Z" '
              'stroke="#4f3715" stroke-width="2.4" fill="rgba(79,55,21,.08)"/><path d="M23 32.5 29.5 39 42 24" '
              'stroke="#4f3715" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
SEAL_GOLD = ('<svg viewBox="0 0 64 64" fill="none"><path d="M32 9 52 16v15c0 12-8 20-20 24-12-4-20-12-20-24V16L32 9Z" '
             'stroke="currentColor" stroke-width="2.4"/><path d="M23 32.5 29.5 39 42 24" stroke="currentColor" '
             'stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def splash_html(nfiles, npdfs, nrows):
    pdfs_txt = f"{npdfs:,}" if npdfs else "—"
    rows_txt = f"{nrows:,}" if nrows else "—"
    return f"""
<div class="fassi-splash" id="fassiSplash">
  <div class="splash-top">
    <div class="mark"><i></i> FASSI</div>
    <div class="meta">Nutraceutical Labelling Practice · Internal</div>
  </div>
  <div class="splash-body">
    <div class="splash-copy">
      <div class="splash-kicker">Label Audit Workspace</div>
      <h1>FSSAI<br>Label <em>Audit.</em></h1>
      <p>A controlled workspace for reviewing nutraceutical and food-supplement labels against the live FSSAI rule library and the firm's control ledger.</p>
    </div>
    <div class="splash-seal-wrap">
      <div class="seal">
        <div class="face"></div>
        <div class="rim"></div>
        <svg class="engrave" viewBox="0 0 304 304" aria-hidden="true">
          <defs><path id="sealPath" d="M152,152 m-131,0 a131,131 0 1,1 262,0 a131,131 0 1,1 -262,0"/></defs>
          <text><textPath href="#sealPath" startOffset="0">FSSAI Labelling Project · Nutraceutical Audit · Control Ledger · </textPath></text>
        </svg>
        <div class="core">{SEAL_BRASS}</div>
      </div>
      <div class="seal-stand"></div>
    </div>
  </div>
  <div class="splash-bottom">
    <span><b>{nfiles}</b> engine files &nbsp;·&nbsp; <b>{pdfs_txt}</b> library PDFs &nbsp;·&nbsp; <b>{rows_txt}</b> ledger rows</span>
    <span>Mace Corporate Associates · New Delhi</span>
  </div>
</div>
"""


def login_left_html(nfiles, npdfs, nrows):
    pdfs_txt = f"{npdfs:,}" if npdfs else "—"
    rows_txt = f"{nrows:,}" if nrows else "—"
    return f"""
<div class="fassi-login-left">
  <div class="ll-top">
    <div class="ll-mark"><i></i> FASSI</div>
    <div class="ll-meta">Nutraceutical Labelling Practice · Internal</div>
  </div>
  <div class="ll-body">
    <div class="ll-kicker">Controlled access</div>
    <h2>Every finding,<br>signed and <em>sealed.</em></h2>
    <p>Audits are stamped with the rule version that produced them. Sign in with the credentials issued for your workspace.</p>
    <ul class="ll-facts">
      <li><b>{nfiles}</b>engine files</li>
      <li><b>{pdfs_txt}</b>library PDFs</li>
      <li><b>{rows_txt}</b>ledger rows</li>
    </ul>
    <div class="ll-credit">
      <span class="lc-firm">Founded by Sushant Mahapatra</span>
      Advocate, Supreme Court of India · Mace Corporate Associates, New Delhi — practising since 1998.
    </div>
  </div>
  <div class="ll-foot">Private workspace · Mace Corporate Associates</div>
  <div class="ll-watermark" aria-hidden="true">
    <div class="lw-ring"></div>
    <div class="lw-ring r2"></div>
    <div class="lw-ring r3"></div>
    <div class="lw-core">{SEAL_SVG}</div>
  </div>
</div>
<div class="fassi-login-right-top">
  <span>FSSAI Nutraceutical Labelling Project</span>
  <span>Internal workspace</span>
</div>
<div class="fassi-login-right-foot">
  <span>© 2027 FASSI · Label Audit Studio</span>
  <span>Mace Corporate Associates</span>
</div>
"""


LOGIN_SECURE = ('<div class="login-secure"><svg viewBox="0 0 24 24" fill="none"><rect x="5" y="10.5" width="14" height="9" rx="2" '
                'stroke="currentColor" stroke-width="1.7"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5" stroke="currentColor" '
                'stroke-width="1.7" stroke-linecap="round"/></svg>Encrypted in transit · access logged per user</div>')


def sidebar_brand_html():
    return f"""
<div class="side-brand">
  <div class="side-brand-mark">{SEAL_SVG}</div>
  <div><div class="side-brand-name">FASSI</div><div class="side-brand-sub">Label Audit</div></div>
</div>
<div class="side-cap">Workspace</div>
"""


def sidebar_bottom_html(user, role, stamp, nfiles):
    initials = (re.sub(r"[^A-Za-z0-9]", "", user or "")[:2] or "U").upper()
    stamp_txt = f"Stamp #{stamp}" if stamp else "Repository copy"
    main_txt = f"#{stamp}" if stamp else "Local"
    role_txt = "Administrator" if role == "admin" else "Analyst"
    return f"""
<div class="side-bottom">
  <div class="side-version">
    <div class="sv-top"><span>Engine</span><i></i></div>
    <div class="sv-main">{html.escape(main_txt)}</div>
    <div class="sv-sub">{html.escape(stamp_txt)} · {nfiles} files</div>
  </div>
  <div class="side-user">
    <div class="avatar">{html.escape(initials)}</div>
    <div><div class="su-name">{html.escape(user or "")}</div><div class="su-role">{role_txt}</div></div>
  </div>
</div>
"""


ABOUT_BODY = """
<div class="about-head">
  <div class="overline">About the practice</div>
  <h2>Mace Corporate <em>Associates.</em></h2>
  <div class="about-lede">Advocates &amp; Solicitors · New Delhi · Established 1998</div>
</div>
<div class="about-grid">
  <div class="about-founder">
    <div class="founder-top">
      <div class="founder-avatar">SM</div>
      <div>
        <div class="founder-name">Sushant Mahapatra</div>
        <div class="founder-role">Advocate, Supreme Court of India · Founder</div>
      </div>
    </div>
    <p>Mace Corporate Associates was founded in 1998 in New Delhi by Sushant Mahapatra, an advocate of the Supreme Court of India. The firm began with intellectual property and company law work, and later built a dedicated health law practice recognised for pharmaceutical, food safety, medical device and regulatory litigation.</p>
    <p>He is the author of the <em>Exhaustive Commentary on the Drugs and Cosmetics Act, 1940, along with Allied Rules</em>, a reference work citing over 900 judgments, and has served as a trainer and resource person for the Central Drugs Standard Control Organisation (CDSCO).</p>
    <p>The firm maintains a presence in almost all major High Courts across India, supported by a proprietary database of legislation and judgments — the foundation of this label audit workspace.</p>
  </div>
  <div class="about-side">
    <div class="about-block">
      <div class="ab-title">Practice focus</div>
      <ul class="ab-list">
        <li>Drugs and Cosmetics Act, 1940</li>
        <li>FSSA &amp; nutraceutical regulations</li>
        <li>Medical Devices Rules, 2017</li>
        <li>DPCO, 2013 &amp; drug pricing</li>
        <li>Drugs and Magic Remedies (Objectionable Advertisements) Act, 1954</li>
        <li>IPR, trade secrets &amp; data protection</li>
      </ul>
    </div>
    <div class="about-block">
      <div class="ab-title">The firm at a glance</div>
      <div class="kv"><span>Established</span><b>1998</b></div>
      <div class="kv"><span>Head office</span><b>New Delhi</b></div>
      <div class="kv"><span>Health law practice</span><b>Since 2006</b></div>
      <div class="kv"><span>High Court presence</span><b>Pan-India</b></div>
    </div>
    <div class="about-block">
      <div class="ab-title">Office</div>
      <div class="about-addr">208A/6A, 1st Floor, Sheikh Sarai Phase I,<br>New Delhi – 110017<br><span>(011) 4611 3619 · macecorpn.com</span></div>
    </div>
  </div>
</div>
<div class="about-foot">
  <span>Internal label audit workspace · Mace Corporate Associates</span>
  <span>Available to all signed-in users</span>
</div>
"""

GRANT_HTML = f"""
<div class="grant" aria-hidden="true">
  <div class="curtain curtain-l"></div>
  <div class="curtain curtain-r"></div>
  <div class="grant-veil"></div>
  <div class="grant-box">
    <div class="grant-ripple"></div>
    <div class="grant-ripple r2"></div>
    <div class="grant-seal">{SEAL_GOLD}</div>
    <div class="grant-label">Access granted</div>
  </div>
</div>
"""

LOGIN_JS = """
var d = window.parent.document;
var card = d.querySelector('.st-key-login_card');
if (card) {
  if (!card.dataset.fassiBound) {
    card.dataset.fassiBound = '1';
    var inputs = card.querySelectorAll('input');
    var btn = card.querySelector('[data-testid="stFormSubmitButton"] button');
    if (inputs.length) {
      setTimeout(function(){ try { var f = inputs[0]; if (!f.value && !f.disabled) f.focus(); } catch(e){} }, 180);
    }
    if (btn) {
      btn.addEventListener('click', function(){
        var list = card.querySelectorAll('input');
        if (list.length < 2) return;
        if (!list[0].value.trim() || !list[1].value) return;
        setTimeout(function(){
          if (!d.contains(card)) return;
          var verifying = true;
          card.classList.add('verifying');
          var p = btn.querySelector('p');
          if (p) { p.textContent = 'Verifying credentials'; } else { btn.textContent = 'Verifying credentials'; }
          function stop(){
            if (!verifying) return;
            verifying = false;
            card.classList.remove('verifying');
            if (p && p.textContent === 'Verifying credentials') p.textContent = 'Sign in';
            if (observer) { try { observer.disconnect(); } catch(e){} }
            clearTimeout(fallback);
          }
          var observer = null;
          try {
            observer = new MutationObserver(function(){ if (card.querySelector('.login-err')) stop(); });
            observer.observe(card, {childList:true, subtree:true});
          } catch(e){}
          var fallback = setTimeout(stop, 6000);
        }, 30);
      });
    }
  }
}
"""

GRANT_JS = """
var d = window.parent.document;
setTimeout(function(){
  var g = d.querySelector('.grant');
  if (g && g.parentNode) g.parentNode.removeChild(g);
}, 3100);
"""
