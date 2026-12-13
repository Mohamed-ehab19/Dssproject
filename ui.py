"""Look and feel only: colours, cards, banners and animations. No calculations here."""
import base64
from html import escape

import streamlit as st

COLORS = ["#7c5cf6", "#f59e0b", "#3b9cf0", "#12b886", "#ec5b8f", "#a78bfa", "#fb7a3c", "#22b8cf", "#84a92c", "#94a3b8"]
AHP, TOPSIS = "#7c5cf6", "#f7941d"


def _uri(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


# Banner artwork (our own drawing): city, road and a delivery truck.
_CITY = _uri(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 220" preserveAspectRatio="xMaxYMax slice">'
    '<circle cx="400" cy="72" r="46" fill="#ffd08a" opacity=".55"/>'
    '<g fill="#fff" opacity=".14">'
    + "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{190 - y}" rx="4"/>' for x, y, w in
              [(70, 110, 38), (114, 80, 30), (150, 124, 46), (202, 96, 28), (300, 118, 34), (340, 92, 26),
               (452, 100, 40), (496, 130, 24)])
    + '</g><g fill="#ffd9a8" opacity=".5">'
    + "".join(f'<rect x="{x}" y="{y}" width="5" height="7"/>' for x in (121, 132, 209, 219, 347, 356, 462, 476)
              for y in (108, 126, 144))
    + '</g><rect y="190" width="520" height="30" fill="#1b0f3d" opacity=".55"/>'
    '<path d="M0 206h520" stroke="#fff" stroke-width="3" stroke-dasharray="22 18" opacity=".35"/></svg>')
_TRUCK = _uri(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 230 120">'
    '<rect x="4" y="14" width="142" height="78" rx="9" fill="#fff"/>'
    '<rect x="4" y="68" width="142" height="12" fill="#f7941d"/>'
    '<text x="75" y="44" font-family="Arial" font-size="17" font-weight="700" fill="#4c1d95" text-anchor="middle">SMART</text>'
    '<text x="75" y="62" font-family="Arial" font-size="13" font-weight="700" fill="#f7941d" text-anchor="middle">DECISIONS</text>'
    '<path d="M152 38h38c6 0 11 3 14 8l18 27c2 3 3 6 3 9v10h-73z" fill="#f7941d"/>'
    '<path d="M160 46h28l17 25h-45z" fill="#dbeafe"/>'
    '<rect x="4" y="90" width="221" height="9" rx="4" fill="#2e1a63"/>'
    + "".join(f'<circle cx="{x}" cy="100" r="17" fill="#1b0f3d"/><circle cx="{x}" cy="100" r="7" fill="#cbd5e1"/>'
              for x in (42, 182))
    + '</svg>')

# light-dark(a, b): first colour in light mode, second in dark mode. Streamlit sets the mode on
# the page itself, so everything follows the menu switch at once.
_CSS = """<style>
.stApp{background-image:radial-gradient(900px 420px at 100% 0,light-dark(#ffeeda,#2b1d33),transparent 70%),
  radial-gradient(900px 520px at 0 30%,light-dark(#eee8ff,#1d1640),transparent 70%)}
[data-testid="stHeader"]{background:transparent}
.block-container{max-width:1240px;padding-top:3rem}

@keyframes up{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes drive{0%{transform:translateX(-90px);opacity:0}100%{transform:none;opacity:1}}
@keyframes bob{50%{transform:translateY(-3px)}}
@keyframes float{50%{transform:translateY(-8px)}}
@keyframes shine{0%,60%{left:-60%}100%{left:130%}}

/* tabs as pills */
[data-testid="stTabs"] [role="tablist"]{gap:6px;padding:6px;border-radius:16px;
  background:light-dark(#ffffffcc,#1c1930cc);border:1px solid light-dark(#e9e4fa,#322c52)}
[data-testid="stTabs"] [role="tab"]{height:auto;padding:8px 16px;border-radius:11px;transition:background .25s,transform .25s}
[data-testid="stTabs"] [role="tab"]:hover{background:light-dark(#f1edff,#2a2448);transform:translateY(-1px)}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{background:linear-gradient(120deg,#5b3df0,#8b4fe8)}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] *{color:#fff!important}
[data-testid="stTabs"] [data-baseweb="tab-highlight"],[data-testid="stTabs"] [data-baseweb="tab-border"],
[data-testid="stTabs"] .react-aria-SelectionIndicator{display:none}

/* buttons, inputs, cards */
.stButton button,.stDownloadButton button{border-radius:12px;font-weight:600;transition:transform .2s,box-shadow .2s}
.stButton button:hover:enabled,.stDownloadButton button:hover{transform:translateY(-2px);box-shadow:0 8px 18px #6d4aff33}
.stButton button[kind="primary"]{background:linear-gradient(120deg,#5b3df0,#8b4fe8);border:0}
[class*="st-key-card"]{background:light-dark(#fff,#1c1930);border:1px solid light-dark(#ebe7f8,#322c52)!important;
  border-radius:18px;box-shadow:0 8px 24px light-dark(#4c1d9512,#00000040);padding:18px 20px;animation:up .6s both}
[data-testid="stExpander"] details{border-radius:14px;background:light-dark(#ffffffcc,#1c1930cc)}
h2,h3{letter-spacing:-.01em}
@media(max-width:640px){h1{font-size:28px!important}}

.x{display:flex;flex-direction:column;gap:12px}
.x *{box-sizing:border-box;margin:0;padding:0}
.x h4{font-size:18px;font-weight:800;line-height:1.3}
.x .sub{font-size:13px;color:light-dark(#6b6a85,#a7a3c2)}

/* banner */
.x.hero{position:relative;overflow:hidden;border-radius:22px;min-height:178px;padding:24px 32px;justify-content:center;
  color:#fff;background:linear-gradient(105deg,#3b1d78 0%,#5b34b8 45%,#a05aa8 75%,#f0a26b 100%);
  box-shadow:0 14px 30px #4c1d9533;animation:up .5s both}
.x.hero .city{position:absolute;inset:0 0 0 auto;width:58%;background:url("__CITY__") right bottom/cover no-repeat;
  -webkit-mask-image:linear-gradient(90deg,transparent,#000 40%);mask-image:linear-gradient(90deg,transparent,#000 40%)}
.x.hero .truck{position:absolute;right:56px;bottom:8px;width:210px;height:110px;animation:drive 1.3s cubic-bezier(.2,.8,.2,1) both}
.x.hero .truck i{display:block;width:100%;height:100%;background:url("__TRUCK__") center/contain no-repeat;animation:bob .9s ease-in-out infinite}
.x.hero .badge{position:relative;align-self:flex-start;border:1px solid #ffffff66;background:#ffffff1f;border-radius:20px;
  padding:5px 14px;font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase}
.x.hero .title{position:relative;font-size:38px;font-weight:800;line-height:1.15}
.x.hero .text{position:relative;max-width:560px;font-size:15px;opacity:.95}
@media(max-width:800px){.x.hero .truck,.x.hero .city{display:none}.x.hero .title{font-size:28px}}

/* team name at the top */
.x.brand{flex-direction:row;align-items:center;gap:12px}
.x.brand .logo{width:46px;height:46px;border-radius:14px;display:flex;align-items:center;justify-content:center;color:#fff;
  font-size:26px;font-weight:800;background:linear-gradient(135deg,#5b3df0,#f7941d);box-shadow:0 8px 18px #6d4aff44;animation:float 3s ease-in-out infinite}
.x.brand b{display:block;font-size:24px;font-weight:800;letter-spacing:.18em;line-height:1.2;
  background:linear-gradient(90deg,#6d4aff,#f7941d);-webkit-background-clip:text;background-clip:text;color:transparent}

/* number cards */
.x .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}
.x .kpi{--c:#7c5cf6;display:flex;align-items:center;gap:16px;padding:18px 20px;border-radius:18px;border:1px solid light-dark(#ebe7f8,#322c52);
  border-left:5px solid var(--c);background:linear-gradient(120deg,color-mix(in srgb,var(--c) 14%,light-dark(#fff,#1c1930)),light-dark(#fff,#1c1930) 65%);
  animation:up .6s both;transition:transform .25s,box-shadow .25s}
.x .kpi:hover{transform:translateY(-5px);box-shadow:0 14px 26px color-mix(in srgb,var(--c) 28%,transparent)}
.x .kpi .ico{width:54px;height:54px;flex:none;border-radius:15px;display:flex;align-items:center;justify-content:center;
  font-size:25px;background:color-mix(in srgb,var(--c) 16%,light-dark(#fff,#1c1930));transition:transform .3s}
.x .kpi:hover .ico{transform:rotate(-8deg) scale(1.12)}
.x .kpi small{display:block;font-size:12px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;color:var(--c)}
.x .kpi b{display:block;font-size:30px;font-weight:800;line-height:1.25}

/* ranking list */
.x .row{display:flex;align-items:center;gap:12px;padding:9px 8px;border-bottom:1px solid light-dark(#f0edf9,#2a2545);
  border-radius:12px;animation:up .5s both;transition:background .2s,transform .2s}
.x .row:hover{background:light-dark(#f5f2ff,#27213f);transform:translateX(4px)}
.x .medal{width:32px;height:32px;flex:none;border-radius:50%;display:flex;align-items:center;justify-content:center;
  font-weight:800;font-size:14px;color:#1e1b3a;background:#ddd6fe}
.x .row .nm{flex:1;font-weight:700}
.x .row .bar{height:5px;border-radius:4px;margin-top:4px;transform-origin:left;animation:grow 1s .2s both}
.x .score{border-radius:10px;padding:4px 12px;font-weight:800;font-variant-numeric:tabular-nums;
  background:light-dark(#f1edff,#2d2650);color:light-dark(#4527c4,#c4b5fd)}

/* recommended card */
.x.gold{position:relative;overflow:hidden;align-items:center;text-align:center;gap:8px;border-radius:18px;padding:22px 18px;
  border:1px solid #f4b84a;background:linear-gradient(180deg,light-dark(#fffaf0,#2c2417),light-dark(#ffeec9,#3d2d12));
  animation:up .6s both;transition:transform .25s,box-shadow .25s;min-height:392px;justify-content:center}
.x.gold:hover{transform:translateY(-5px);box-shadow:0 16px 30px #f59e0b44}
.x.gold::after{content:"";position:absolute;top:0;bottom:0;left:-60%;width:40%;transform:skewX(-20deg);
  background:linear-gradient(90deg,transparent,#ffffff55,transparent);animation:shine 4s infinite}
.x.gold .cup{font-size:74px;line-height:1.2;animation:float 3s ease-in-out infinite}
.x.gold .ribbon{background:linear-gradient(120deg,#f7b733,#e8890c);color:#3b2400;font-weight:800;font-size:13px;border-radius:8px;padding:4px 16px}
.x.gold .name{font-size:25px;font-weight:800;line-height:1.25}
.x.gold .pill{border:1px solid #f4b84a;border-radius:14px;padding:6px 18px;font-weight:700;background:light-dark(#fff,#1c1930)}
.x.gold .pill b{color:#e8720c;font-size:20px}

/* insight lines and chips */
.x .insight{--c:#7c5cf6;display:flex;gap:12px;align-items:center;padding:11px 14px;border-radius:13px;border-left:4px solid var(--c);
  background:color-mix(in srgb,var(--c) 11%,light-dark(#fff,#1c1930));font-weight:600;font-size:14px;animation:up .5s both;transition:transform .2s}
.x .insight:hover{transform:translateX(5px)}
.x .insight i{width:24px;height:24px;flex:none;border-radius:50%;background:var(--c);color:#fff;font-style:normal;
  display:flex;align-items:center;justify-content:center;font-size:13px}
.x .chip{display:inline-block;border-radius:20px;padding:5px 12px;margin:0 6px 6px 0;font-size:13px;font-weight:700}
.x .chip.good{background:light-dark(#e4f8ee,#123527);color:light-dark(#08704a,#7fe0b0)}
.x .chip.bad{background:light-dark(#fff0e1,#3a2a17);color:light-dark(#a04a06,#f5c58a)}

/* tables */
.x .scroll{overflow-x:auto}
.x table{width:100%;border-collapse:collapse;font-size:14px}
.x th{border:0;border-bottom:2px solid light-dark(#e6e0fb,#3a3360);background:light-dark(#f6f3ff,#231e3d);padding:10px;text-align:center}
.x td{border:0;border-bottom:1px solid light-dark(#f0edf9,#2a2545);padding:11px 10px;text-align:center}
.x th:first-child,.x td:first-child{text-align:left;font-weight:700}
.x tbody tr,.x tr{transition:background .2s}
.x tr:hover td{background:light-dark(#f5f2ff,#27213f)}
.x tr.win td{background:light-dark(#fff7e3,#332a16)}
.x tr.win td:first-child{box-shadow:inset 4px 0 #f59e0b}
.x .hint{display:inline-block;margin-top:5px;border-radius:12px;padding:2px 9px;font-size:11px;font-weight:700}
.x .best{display:inline-block;border:1px solid #6ee7a8;border-radius:20px;padding:2px 12px;font-weight:800;
  background:light-dark(#e4f8ee,#123527);color:light-dark(#08704a,#7fe0b0)}
.x .tag{background:#f7b733;color:#3b2400;border-radius:12px;padding:1px 8px;margin-left:8px;font-size:12px;font-weight:800}

/* results banner */
.x .duo{display:grid;grid-template-columns:2fr 1fr;gap:16px}
@media(max-width:800px){.x .duo{grid-template-columns:1fr}}
.x .winner{display:flex;flex-wrap:wrap;gap:16px;justify-content:space-between;align-items:center;border-radius:18px;padding:22px 26px;
  color:#fff;background:linear-gradient(110deg,#4c1d95,#5b3df0 55%,#b4537a);animation:up .5s both}
.x .winner .name{font-size:28px;font-weight:800}
.x .winner .label{color:#ffe08a;font-size:13px;font-weight:700}
.x .winner .num{text-align:right;margin-left:18px;display:inline-block}
.x .winner .num b{font-size:34px}
.x .why{border-radius:18px;padding:18px 20px;border:1px solid #f4c46a;background:light-dark(#fffaf0,#2c2417);animation:up .6s both}

@media(prefers-reduced-motion:reduce){.x,.x *,[class*="st-key-card"]{animation:none!important;transition:none!important}}
</style>""".replace("__CITY__", _CITY).replace("__TRUCK__", _TRUCK)


def style():
    st.html(_CSS)


def brand():
    st.html('<div class="x brand"><span class="logo">O</span><div><b>OPTIMA</b><span class="sub">Decision Support Team</span></div></div>')


def hero(badge, title, text):
    st.html(f'<div class="x hero"><div class="city"></div><div class="truck"><i></i></div><span class="badge">{escape(badge)}</span>'
            f'<div class="title">{escape(title)}</div><div class="text">{escape(text)}</div></div>')
