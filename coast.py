"""Original Ocean Drive masthead, rendered locally."""

from base64 import b64encode


def skyline():
    leaves = "".join(
        f'<path transform="rotate({angle}) scale({s} 1)" d="M0 0 Q50 -58 105 4 Q81 -10 69 -8 L62 -16 L64 -7 L47 -9 L40 -17 L42 -7 Q20 -9 0 0"/>'
        for s in (1, -1)
        for angle in (-67, -22, 17, 56, 84)
    )
    palms = "".join(
        f'<g transform="translate({x} {y}) scale({s})" fill="#160f32"><path d="M-5 0 Q10 85 -26 280 L-5 280 Q16 85 2 0"/>{leaves}</g>'
        for x, y, s in [
            (491, 158, 0.42),
            (558, 116, 0.67),
            (1015, 136, 0.65),
            (1100, 76, 0.94),
        ]
    )
    balconies = "".join(
        f'<rect x="834" y="{y}" width="310" height="22" rx="11" fill="#432857" stroke="#ff97ae" stroke-width="4"/><path d="M850 {y+4}h255" stroke="#63fff1" stroke-width="3"/>'
        for y in (140, 172, 204)
    )
    water = "".join(
        f'<rect x="{700+(i*43)%93-65}" y="{242+i*3}" width="{15+i%6*10}" height="2" fill="#ffabb0"/>'
        for i in range(23)
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 310">
    <defs>
    <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#56369c"/><stop offset=".39" stop-color="#ff5691"/><stop offset=".77" stop-color="#ffae7c"/></linearGradient>
    <linearGradient id="fade"><stop offset=".24" stop-color="#150f35"/><stop offset=".52" stop-color="#150f35" stop-opacity="0"/></linearGradient>
    <pattern id="lines" width="5" height="12" patternUnits="userSpaceOnUse"><rect width="5" height="9" fill="white"/></pattern>
    <mask id="stripes"><rect width="1160" height="310" fill="url(#lines)"/><rect width="1160" height="126" fill="white"/></mask>
    </defs><rect width="1160" height="310" fill="url(#sky)"/>
    <circle cx="703" cy="151" r="100" fill="#ffe59c" mask="url(#stripes)"/>
    <path fill="#712960" d="M480 235v-45h90v-15h17v26h20v-9h19v35h135v-39h22v-24h27v48h40v30z"/>
    <path fill="#137c9d" d="M0 232h1160v78H0z"/><path stroke="#83fff4" stroke-width="4" d="M0 233h1160"/>{water}
    <path fill="#ff998e" d="M845 242V128h70V98h46V75h37v32h162v150z"/>{balconies}
    <path fill="#251842" stroke="#ff7ba4" stroke-width="4" d="M922 241V60h39v181"/>
    <text fill="#78fff1" font-family="monospace" font-size="25" x="934" y="94"><tspan>H</tspan><tspan x="934" dy="28">O</tspan><tspan x="934" dy="28">T</tspan><tspan x="934" dy="28">E</tspan><tspan x="934" dy="28">L</tspan></text>
    <path fill="#160f32" d="M750 244l410 -10v76H990z"/>{palms}
    <rect width="1160" height="310" fill="url(#fade)"/></svg>"""
    return b64encode(svg.encode()).decode()


def masthead():
    return """<style>
.block-container{padding-top:4rem;max-width:1350px}
.miami{background:#150f35 url(data:image/svg+xml;base64,ART) right center/cover no-repeat;border:1px solid #fb73a4;border-radius:8px;padding:4% 4%;box-shadow:0 4px 0 #44ddd6;container-type:inline-size;margin-bottom:8px}
.miami small,.dial{font:bold 12px monospace;letter-spacing:2px;color:#74fff1}
[data-testid=stAppViewContainer] .miami h1{font:italic 1000 clamp(40px,7.1cqw,105px)/1.1 Arial,sans-serif;letter-spacing:-.065em;padding:5px 0 12px;color:#fff2ce;text-shadow:2px 3px #f63987,4px 6px #582080;transform:skewX(-6deg)}
[data-testid=stAppViewContainer] .miami span{color:#ff8bb9}
.miami .copy{max-width:42%;font-size:clamp(15px,1.8cqw,21px);line-height:1.35;text-shadow:0 1px 4px #150f35}
[data-testid=stMetric]{padding:16px;background:#201c3b;border-top:3px solid #ff74ae;border-radius:5px}
[data-testid=stMetricValue]{color:#68f3e4;font-family:monospace}
[data-testid=stSidebar] h2,h3{color:#ff98bb}
button[role=tab] p{font-weight:700}
@media(max-width:1050px){.miami{background-size:100% auto;background-position:center bottom;padding-bottom:29%}.miami .copy{max-width:100%}[data-testid=stAppViewContainer] .miami h1{font-size:12cqw}}
@media(prefers-reduced-motion:no-preference){.dial{animation:lightup .65s ease-out}@keyframes lightup{from{opacity:.4;letter-spacing:3px}}}
[role=tablist]{flex-wrap:wrap!important;height:auto!important;gap:0.85rem!important}[role=tab]{padding:0 0.2rem!important} [data-baseweb=tab-highlight]{display:none}button[aria-selected=true][role=tab]{border-bottom:2px solid #ff74ae!important}</style><div class="miami"><small>MIAMI BEACH  /  COUNTY GUIDE</small><h1>FIRST <span>MOVE</span></h1><div class="copy">Where should you live after graduation? Rank U.S. counties and see how far your first salary goes.</div></div>""".replace(
        "base64,ART", "base64," + skyline()
    )
