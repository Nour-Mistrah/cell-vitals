# app/app.py
# Cell-vitals: shows saved results only. The app trains nothing.
# Use:  streamlit run app/app.py
import os
import time
import altair as alt
import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
LIKELY = 2              # 98% of the answers in the final test were within 2 points
INK, GOOD, AGEING, WEAK = '#10333A', '#17A589', '#F2B134', '#E4572E'
FONT = "Archivo, 'Source Sans', 'Source Sans Pro', sans-serif"
PAGES = ['All batteries', 'One battery', 'Real homes']

st.set_page_config(page_title='Cell-vitals', page_icon='🔋', layout='wide')

st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..125,400..800&display=swap');
html, body, .stApp, .stApp p, .stApp label, .stApp button, .stApp li, .stApp input {font-family: 'Archivo', 'Source Sans', 'Source Sans Pro', sans-serif;}
.block-container {max-width: 1180px; padding-top: 2.2rem;}
.brand {font-size: 1.25rem; font-weight: 700; font-stretch: 115%; padding-top: .35rem;}
.say {font-size: clamp(2rem, 4.6vw, 3.5rem); line-height: 1.04; font-weight: 750; font-stretch: 112%;
      letter-spacing: -.02em; margin: 1.2rem 0 .5rem; max-width: 20ch; text-wrap: balance;}
.sub {font-size: 1.08rem; max-width: 62ch; opacity: .82; margin-bottom: 1.1rem;}
.rack {background: #10333A; border-radius: 22px; padding: 30px 26px 20px; display: grid; gap: 20px 6px;
       grid-template-columns: repeat(auto-fit, minmax(66px, 1fr)); justify-items: center;}
.rack a, .rack a:hover {text-decoration: none; color: #DDE9EA; display: block; text-align: center; border-radius: 10px;}
.rack a:focus-visible {outline: 3px solid #fff; outline-offset: 4px;}
.rack a:hover .can {filter: brightness(1.18);}
.can {width: 38px; height: 96px; margin: 7px auto 7px; position: relative; border-radius: 7px; background: #21484F;
      border: 2px solid #4F7379;}
.can::before {content: ''; position: absolute; top: -8px; left: 11px; width: 12px; height: 6px; border-radius: 3px 3px 0 0; background: #8FA9AD;}
.can i {position: absolute; left: 2px; right: 2px; bottom: 2px; border-radius: 4px; min-height: 3px;}
.can.done {border-style: dashed; background: none; opacity: .55;}
.pct {font-weight: 700; font-size: 1rem; font-variant-numeric: tabular-nums;}
.name {font-size: .78rem; opacity: .72;}
.key {display: flex; flex-wrap: wrap; gap: 6px 22px; font-size: .92rem; margin: .8rem 0 1.8rem;}
.key b {display: inline-block; width: 13px; height: 13px; border-radius: 4px; margin-right: 7px; vertical-align: -1px;}
.row {display: grid; grid-template-columns: 90px 92px 1fr 190px; gap: 18px; align-items: center; padding: 13px 4px;
      border-top: 1px solid #C9D5D8; font-variant-numeric: tabular-nums;}
.row strong {font-size: 1.35rem; font-weight: 750;}
.bar {height: 12px; border-radius: 6px; background: #DCE5E7; position: relative;}
.bar i {position: absolute; top: 0; bottom: 0; border-radius: 6px; opacity: .38;}
.bar u {position: absolute; top: -4px; width: 4px; height: 20px; border-radius: 2px; margin-left: -2px;}
.big {width: 128px; height: 300px; margin: 26px auto 0; position: relative; border-radius: 20px; background: #DCE5E7; border: 5px solid #10333A;}
.big::before {content: ''; position: absolute; top: -20px; left: 38px; width: 42px; height: 15px; border-radius: 7px 7px 0 0; background: #10333A;}
.big i {position: absolute; left: 5px; right: 5px; bottom: 5px; border-radius: 11px; min-height: 6px; transition: height .35s;}
.fact {border-top: 3px solid #10333A; padding-top: .7rem;}
.fact strong {font-size: 1.9rem; font-weight: 750; display: block; line-height: 1.15;}
.fact span {opacity: .82;}
.note {background: #FFF1D0; border-radius: 12px; padding: 13px 17px; margin-top: 2.6rem; font-size: .95rem;}
@media (max-width: 640px) {.row {grid-template-columns: 62px 66px 1fr;} .row em {grid-column: 1 / -1;}}
</style>''', unsafe_allow_html=True)

lab = pd.read_parquet(f'{HERE}/svr_test.parquet').sort_values(['cell', 'cycle'])
home = pd.read_parquet(f'{HERE}/home_15_capacity.parquet').sort_values('time')
last_cycle = lab.groupby('cell')['cycle'].max()
left = {level: pd.read_parquet(f'{HERE}/cycles_left_{level}.parquet').set_index('cell') for level in [90, 95]}

# keep the choices when the page changes, and open a battery that was clicked in the rack
state = st.session_state
for name, value in [('page', PAGES[0]), ('limit', 90), ('today', 450), ('cell', 'b2c22')]:
    state[name] = state.get(name, value)
if 'battery' in st.query_params:
    if st.query_params['battery'] in last_cycle.index:
        state.page, state.cell = PAGES[1], st.query_params['battery']
        state.limit = min(max(int(st.query_params.get('limit', 90)), 82), 95)
        state.open_at = int(st.query_params.get('at', 450))
    st.query_params.clear()
if 'after_play' in state:
    state.today = state.pop('after_play')


def color(value):
    shown = round(value)                                # the same number that is written on the page
    return WEAK if shown < state.limit else AGEING if shown < 95 else GOOD


def fill(value):
    # the battery looks empty at 80%, because that is the end of its life
    return min(max((value - 80) / 20, 0), 1) * 100


def health(value):
    return '80% or less' if value <= 80.5 else f'{value:.0f}%'      # the model never saw less than 80%


def cycles(cell, cycle):
    # the newest prediction made until now, minus the cycles used since then
    for level in [90, 95]:
        if cell in left[level].index and left[level].loc[cell, 'cycle'] <= cycle:
            r = left[level].loc[cell]
            n = r['predicted'] - (cycle - r['cycle'])
            return 'fewer than 10 cycles left' if n < 10 else f'about {round(n, -1):.0f} cycles left'
    return 'too early to say'


def rack(today):
    now = lab[lab['cycle'] <= today].groupby('cell').tail(1).set_index('cell')
    alive = now[last_cycle[now.index] >= today]
    weak = alive[alive['prediction'].round() < state.limit]
    n = len(weak)
    title = 'All batteries are fine' if n == 0 else '1 battery needs checking' if n == 1 else f'{n} batteries need checking'
    if len(alive) == 0:
        title = 'All batteries have reached the end'
    page = f'<div class="say">{title}</div><div class="sub">{len(alive)} of 25 are still in use after {today} cycles. '
    page += 'Click a battery to open it.</div><div class="rack">'
    for cell in now.index:
        value = now.loc[cell, 'prediction']
        link = f'<a href="?battery={cell}&at={today}&limit={state.limit}" target="_self">'
        if cell in alive.index:
            page += f'{link}<div class="can"><i style="height:calc({fill(value):.0f}% - 4px);background:{color(value)}"></i></div>'
            page += f'<div class="pct">{max(value, 80):.0f}%</div><div class="name">{cell}</div></a>'
        else:
            page += f'{link}<div class="can done"></div><div class="pct">ended</div><div class="name">{cell}</div></a>'
    page += f'</div><div class="key"><span><b style="background:{WEAK}"></b>Check first, below {state.limit}%</span>'
    page += f'<span><b style="background:{AGEING}"></b>Ageing, {state.limit} to 95%</span>' if state.limit < 95 else ''
    page += f'<span><b style="background:{GOOD}"></b>Healthy, 95% or more</span><span>An empty battery means 80%: time to replace it</span></div>'
    return page, weak.sort_values('prediction')


a, b = st.columns([1, 2.2])
a.markdown('<div class="brand">Cell-vitals</div>', unsafe_allow_html=True)
b.segmented_control('Page', PAGES, key='page', label_visibility='collapsed')

if state.page == PAGES[1]:
    a, b, c = st.columns([1, 1.6, 1.2], gap='large')
    a.selectbox('Battery', list(last_cycle.index), key='cell')
    one = lab[lab['cell'] == state.cell]
    options = list(one['cycle'])
    start = min(options, key=lambda x: abs(x - state.get('open_at', 450)))
    cycle = b.select_slider('Cycles used so far', options=options, value=start)
    c.slider('Warn me below (%)', 82, 95, key='limit')
    past = one[one['cycle'] <= cycle]
    value = past['prediction'].iloc[-1]

    a, b = st.columns([1, 2.6], gap='large')
    a.markdown(f'<div class="big"><i style="height:calc({fill(value):.0f}% - 10px);background:{color(value)}"></i></div>', unsafe_allow_html=True)
    verdict = 'Check this battery' if round(value) < state.limit else 'This battery is fine'
    b.markdown(f'<div class="say">{health(value)}<br>{verdict}</div><div class="sub">Its real health is very likely between '
               f'{max(value - LIKELY, 80):.0f} and {min(value + LIKELY, 100):.0f}%. Until 80%: <b>{cycles(state.cell, cycle)}</b>.</div>',
               unsafe_allow_html=True)
    truth = b.toggle('Compare with the health measured in the lab')

    data = past.assign(low=past['prediction'] - LIKELY, high=past['prediction'] + LIKELY)
    x = alt.X('cycle:Q', title='Cycles', scale=alt.Scale(domain=[0, int(options[-1])]))
    y = alt.Scale(domain=[78, 102])
    base = alt.Chart(data)
    chart = base.mark_area(color=GOOD, opacity=0.18).encode(x=x, y=alt.Y('low:Q', title='Health (%)', scale=y), y2='high:Q')
    chart += base.mark_circle(color='#0F766E', size=42, opacity=0.9).encode(
        x=x, y=alt.Y('prediction:Q', scale=y),
        tooltip=[alt.Tooltip('cycle', title='Cycle'), alt.Tooltip('prediction', title='Estimated (%)', format='.1f')]
        + ([alt.Tooltip('truth', title='Measured (%)', format='.1f')] if truth else []))
    if truth:
        chart += base.mark_line(color=INK, strokeWidth=2.5).encode(x=x, y=alt.Y('truth:Q', scale=y))
    chart += alt.Chart(pd.DataFrame({'y': [state.limit]})).mark_rule(color=WEAK, strokeDash=[6, 5], strokeWidth=2).encode(y='y:Q')
    b.altair_chart(chart.properties(height=300, background='transparent').configure_view(stroke=None)
                   .configure_axis(labelFont=FONT, titleFont=FONT, labelColor=INK, titleColor=INK, gridColor='#D5DFE1', labelFontSize=13, titleFontSize=13))
    b.caption('Dots: the estimate. Band: the likely range. Dashed line: your warning limit.' + (' Black line: measured in the lab.' if truth else ''))

elif state.page == PAGES[2]:
    start = home.loc[home['quarter'] == home['quarter'].iloc[0], 'capacity'].median()
    home['health'] = home['capacity'] / start * 100
    middle = home.groupby('quarter').agg(time=('time', 'median'), health=('health', 'median'), size=('health', 'size')).reset_index()
    middle = middle[middle['size'] >= 3]
    loss = 100 - middle['health'].iloc[-1]
    st.markdown(f'<div class="say">A real home battery lost {loss:.0f}% in six years</div><div class="sub">Measured from its normal '
                'daily use, with no special test. The home is in Germany; the battery is lithium (LFP), 195 Ah.</div>', unsafe_allow_html=True)
    x = alt.X('time:T', title=None, axis=alt.Axis(format='%Y', tickCount='year'))
    y = alt.Y('health:Q', title='Health since 2016 (%)', scale=alt.Scale(domain=[84, 102], clamp=True))
    chart = alt.Chart(home[home['health'] >= 84]).mark_circle(color='#9DB4B8', size=26, opacity=0.55).encode(x=x, y=y)
    chart += alt.Chart(middle).mark_line(color='#0F766E', strokeWidth=3, point=alt.OverlayMarkDef(size=85, filled=True, color='#0F766E')).encode(
        x=x, y=y, tooltip=[alt.Tooltip('quarter', title='Quarter'), alt.Tooltip('health', title='Health (%)', format='.1f'),
                           alt.Tooltip('size', title='Measurements')])
    st.altair_chart(chart.properties(height=340, background='transparent').configure_view(stroke=None)
                    .configure_axis(labelFont=FONT, titleFont=FONT, labelColor=INK, titleColor=INK, gridColor='#D5DFE1', labelFontSize=13, titleFontSize=13))
    st.caption(f'Grey: one full discharge. Green: the middle value of three months. {(home["health"] < 84).sum()} bad measurements below 84% are not shown.')
    for column, big, small in zip(st.columns(3, gap='large'), ['1.4%', '2 of 3 homes', '2.2 points'], [
            'average difference from real capacity tests (7 tests)', 'gave an answer. The third never gets nearly empty',
            'average error of a first AI model on homes it had never seen (5 homes, an early result)']):
        column.markdown(f'<div class="fact"><strong>{big}</strong><span>{small}</span></div>', unsafe_allow_html=True)
    st.markdown('<br>', unsafe_allow_html=True)
    st.markdown('#### What a battery needs before we can measure it')
    st.markdown('- Voltage and current saved at least every 5 minutes, without long gaps\n- It sometimes goes from full to nearly empty within a day\n'
                '- Its type, its capacity when new, and the number of cells\n\nIf one of these is missing, the right answer is "not enough data". '
                'The estimates on the other two pages are for lab batteries only.')

else:
    a, b, c = st.columns([2.2, 1.4, .9], gap='large', vertical_alignment='bottom')
    a.slider('Cycles used so far', 50, 1500, step=50, key='today')
    b.slider('Warn me below (%)', 82, 95, key='limit')
    play = c.button('Watch them age', width='stretch')
    place = st.empty()
    if play:
        for today in range(50, 1101, 25):
            place.markdown(rack(today)[0], unsafe_allow_html=True)
            time.sleep(0.16)
        state.after_play = 1100
        st.rerun()
    page, weak = rack(state.today)
    place.markdown(page, unsafe_allow_html=True)
    if len(weak):
        rows = ''
        for cell, r in weak.iterrows():
            v = r['prediction']
            low, high = fill(v - LIKELY), fill(v + LIKELY)
            rows += f'<div class="row"><span>{cell}</span><strong>{max(v, 80):.0f}%</strong><div class="bar">'
            rows += f'<i style="left:{low:.0f}%;width:{high - low:.0f}%;background:{color(v)}"></i><u style="left:{fill(v):.0f}%;background:{INK}"></u></div>'
            rows += f'<em style="font-style:normal">{cycles(cell, r["cycle"])}</em></div>'
        st.markdown('#### Check these first')
        st.markdown(rows, unsafe_allow_html=True)
        st.caption('The bar goes from 80 to 100% health. The mark is the estimate, and the coloured part is its likely range.')

st.markdown('<div class="note"><b>Research data, not a safety check.</b> If a battery is hot, swollen, leaking or smells, '
            'stop using it, keep away from it and call the installer.</div>', unsafe_allow_html=True)
st.caption('Lab data: Severson et al., Nature Energy 2019. Home data: Figgener et al., Nature Energy 2024. Both CC BY 4.0.')
