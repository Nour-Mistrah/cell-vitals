# app/app.py
# Cell-vitals: shows saved results only. The app trains nothing.
# Use:  streamlit run app/app.py
import os
import altair as alt
import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
LIKELY = 2              # 98% of the answers in the final test were within 2 points
COLORS = {'Check': '#C0392B', 'Ageing': '#D08A1D', 'Healthy': '#2E8B5E', 'Ended': '#9AA8AE'}
BRAND, INK, GRID = '#0F5C63', '#17252B', '#E6EBED'
LOGO = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 176 32"><rect x="1" y="6" width="34" height="20" rx="4" fill="#0F5C63"/>
<rect x="36" y="12" width="4" height="8" rx="1.5" fill="#0F5C63"/><path d="M6 16h6l3-5 5 10 3-5h7" fill="none" stroke="#fff" stroke-width="2.2"
stroke-linecap="round" stroke-linejoin="round"/><text x="50" y="22.5" font-family="Helvetica Neue, Arial, sans-serif" font-size="19"
font-weight="600" fill="#17252B">Cell-vitals</text></svg>'''

st.set_page_config(page_title='Cell-vitals', page_icon=':material/battery_horiz_075:', layout='wide')
st.logo(LOGO, size='large')
with open(f'{HERE}/style.css') as file:
    st.markdown(f'<style>{file.read()}</style>', unsafe_allow_html=True)

lab = pd.read_parquet(f'{HERE}/svr_test.parquet').sort_values(['cell', 'cycle'])
home = pd.read_parquet(f'{HERE}/home_15_capacity.parquet').sort_values('time')
last_cycle = lab.groupby('cell')['cycle'].max()
left = {level: pd.read_parquet(f'{HERE}/cycles_left_{level}.parquet').set_index('cell') for level in [90, 95]}

# keep the choices when the page changes
state = st.session_state
for name, value in [('today', 450), ('limit', 90), ('cell', 'b2c27'), ('show', 'All')]:
    state[name] = state.get(name, value)


# ---------- small helpers ----------
def status(value, ended=False):
    if ended:
        return 'Ended'
    return 'Check' if round(value) < state.limit else 'Ageing' if round(value) < 95 else 'Healthy'


def cycles_left(cell, cycle):
    # the newest prediction made until now, minus the cycles used since then
    for level in [90, 95]:
        if cell in left[level].index and left[level].loc[cell, 'cycle'] <= cycle:
            r = left[level].loc[cell]
            n = r['predicted'] - (cycle - r['cycle'])
            return 'Under 10' if n < 10 else f'About {round(n, -1):.0f}'
    return 'Too early'


def likely(value):
    return f'{max(value - LIKELY, 80):.0f} to {min(value + LIKELY, 100):.0f}%'


def title(name, text):
    st.markdown(f'# {name}')
    st.markdown(f'<p class="lead">{text}</p>', unsafe_allow_html=True)


def key_numbers(items):
    boxes = ''.join(f'<div class="kpi"><span>{a}</span><strong>{b}</strong><small>{c}</small></div>' for a, b, c in items)
    st.markdown(f'<div class="kpis">{boxes}</div>', unsafe_allow_html=True)


def draw(chart, height):
    chart = chart.properties(height=height).configure_view(stroke=None)
    chart = chart.configure_axis(labelColor='#54656D', titleColor='#54656D', gridColor=GRID, domainColor='#C5CFD3', tickColor='#C5CFD3',
                                 labelFontSize=12, titleFontSize=12, titleFontWeight='normal')
    st.altair_chart(chart.configure_legend(labelColor=INK, labelFontSize=12, title=None, orient='top'), theme=None)


def limit_line():
    return alt.Chart(pd.DataFrame({'y': [state.limit]})).mark_rule(color=COLORS['Check'], strokeDash=[5, 4], strokeWidth=1.5).encode(y='y:Q')


# ---------- page 1: all batteries ----------
def overview():
    title('All batteries', 'Demo with recorded data from 25 laboratory batteries. With real batteries, this page would show their health today.')
    with st.container(key='bar'):
        a, b = st.columns([2, 1], gap='large')
        a.slider('Show the batteries after this many cycles', 50, 1500, step=50, key='today',
                 help='One cycle is one full charge and one full discharge. The lab recorded the whole life of each battery.')
        b.slider('Warning limit (% health)', 82, 95, key='limit')

    rows = []
    for cell, one in lab[lab['cycle'] <= state.today].groupby('cell'):
        value, ended = max(one['prediction'].iloc[-1], 80), last_cycle[cell] < state.today
        rows.append({'Battery': cell, 'Status': status(value, ended), 'Health': value, 'Likely range': likely(value),
                     'Cycles left': '0' if ended else cycles_left(cell, state.today), 'Trend': list(one['prediction'].iloc[::3].round(1))})
    fleet = pd.DataFrame(rows)
    fleet['last'] = fleet['Status'] == 'Ended'
    fleet = fleet.sort_values(['last', 'Health']).drop(columns='last')
    count = fleet['Status'].value_counts()
    used = fleet[fleet['Status'] != 'Ended']
    key_numbers([('Batteries in use', f'{len(used)} of 25', f'{count.get("Ended", 0)} at the end of life'),
                 ('Need checking', count.get('Check', 0), f'below {state.limit}% health'),
                 ('Average health', f'{used["Health"].mean():.1f}%' if len(used) else 'None', 'of the batteries in use'),
                 ('Lowest health', f'{used["Health"].min():.0f}%' if len(used) else 'None', used['Battery'].iloc[0] if len(used) else 'all have ended')])

    a, b = st.columns([2.6, 1], gap='medium')
    with a:
        c, d = st.columns([4, 1], vertical_alignment='bottom')
        c.segmented_control('Show', ['All', 'Check', 'Ageing', 'Healthy', 'Ended'], key='show', label_visibility='collapsed',
                            format_func=lambda s: f'{s} ({len(fleet) if s == "All" else count.get(s, 0)})')
        table = fleet if state.show in ['All', None] else fleet[fleet['Status'] == state.show]
        table = table.reset_index(drop=True)
        d.download_button('Export', table.drop(columns='Trend').round(1).to_csv(index=False), 'cell_vitals_fleet.csv', 'text/csv',
                          icon=':material/download:', width='stretch')
        chosen = None
        if len(table) == 0:
            st.info('No batteries with this status. Choose All, or move the sliders.')
        else:
            styled = table.style.map(lambda s: f'color: {COLORS[s]}; font-weight: 600', subset=['Status'])
            picked = st.dataframe(styled, hide_index=True, on_select='rerun', selection_mode='single-row', height=min(430, 38 + 36 * len(table)), row_height=36,
                                  key=f'fleet_{state.today}_{state.limit}_{state.show}', column_config={
                'Health': st.column_config.ProgressColumn('Health (80 to 100%)', format='%.0f%%', min_value=80, max_value=100),
                'Cycles left': st.column_config.TextColumn('Cycles left', help='Estimated cycles until 80% health'),
                'Trend': st.column_config.LineChartColumn('Trend', y_min=80, y_max=101)})
            chosen = table.iloc[picked.selection.rows[0] if picked.selection.rows else 0]
    if chosen is not None:
        with b.container(key='panel'):
            value, low = chosen['Health'], max(chosen['Health'] - LIKELY, 80)
            high = min(chosen['Health'] + LIKELY, 100)
            st.markdown(f'<div class="head">{chosen["Battery"]}<span class="tag {chosen["Status"]}">{chosen["Status"]}</span></div>'
                        f'<div class="value">{value:.0f}%</div><div class="lead">estimated health</div>'
                        f'<div class="range"><i style="left:{(low - 80) * 5:.0f}%;width:{(high - low) * 5:.0f}%"></i>'
                        f'<u style="left:{min((value - 80) * 5, 99):.0f}%"></u></div><div class="ends"><span>80%</span><span>100%</span></div>'
                        f'<div class="facts"><span>Likely range</span><b>{chosen["Likely range"]}</b><span>Cycles left</span><b>{chosen["Cycles left"]}</b>'
                        f'<span>Cycles used</span><b>{min(state.today, last_cycle[chosen["Battery"]])}</b></div>', unsafe_allow_html=True)
            if st.button('Open battery report', type='primary', width='stretch'):
                state.cell = chosen['Battery']
                st.switch_page(pages[1])
            st.caption('Select a row in the table to see another battery.')

    st.markdown('### Health over time')
    past = lab[lab['cycle'] <= state.today].merge(fleet[['Battery', 'Status']], left_on='cell', right_on='Battery')
    lines = alt.Chart(past).mark_line(strokeWidth=1.6, opacity=.8).encode(
        x=alt.X('cycle:Q', title='Cycles used', axis=alt.Axis(tickCount=10)), y=alt.Y('prediction:Q', title='Estimated health (%)', scale=alt.Scale(domain=[78, 102])),
        detail='cell:N', color=alt.Color('Status:N', scale=alt.Scale(domain=list(COLORS), range=list(COLORS.values()))),
        tooltip=[alt.Tooltip('cell', title='Battery'), alt.Tooltip('cycle', title='Cycle'), alt.Tooltip('prediction', title='Health (%)', format='.1f')])
    draw(lines + limit_line(), 300)
    st.caption(f'One line for each battery. The dashed line is your warning limit, {state.limit}%.')


# ---------- page 2: one battery ----------
def battery():
    title('Battery report', 'The health history of one battery, and the comparison with its laboratory measurement.')
    with st.container(key='bar'):
        a, b, c = st.columns([1, 2, 1], gap='large')
        a.selectbox('Battery', list(last_cycle.index), key='cell')
        one = lab[lab['cell'] == state.cell]
        options = list(one['cycle'])
        cycle = b.select_slider('Cycles used so far', options=options, value=min(options, key=lambda x: abs(x - state.today)))
        c.slider('Warning limit (% health)', 82, 95, key='limit')
    past = one[one['cycle'] <= cycle]
    value = max(past['prediction'].iloc[-1], 80)
    now = status(value)
    key_numbers([('Estimated health', f'{value:.0f}%', f'<span class="tag {now}" style="display:inline-block">{now}</span>'),
                 ('Likely range', likely(value), '98% of the test answers were within 2 points'),
                 ('Cycles left', cycles_left(state.cell, cycle), 'until 80% health'),
                 ('Cycles used', cycle, 'full charges and discharges')])

    a, b = st.columns([3, 1], vertical_alignment='bottom')
    a.markdown('### Health history')
    truth = b.toggle('Show laboratory measurement')
    base = alt.Chart(past.assign(low=past['prediction'] - LIKELY, high=past['prediction'] + LIKELY))
    x = alt.X('cycle:Q', title='Cycles used', axis=alt.Axis(tickCount=10), scale=alt.Scale(domain=[0, int(options[-1])]))
    y = alt.Scale(domain=[78, 102])
    tips = [alt.Tooltip('cycle', title='Cycle'), alt.Tooltip('prediction', title='Estimated (%)', format='.1f')]
    tips += [alt.Tooltip('truth', title='Measured (%)', format='.1f')] if truth else []
    chart = base.mark_area(color=BRAND, opacity=.13).encode(x=x, y=alt.Y('low:Q', title='Health (%)', scale=y, axis=alt.Axis(tickCount=6)), y2='high:Q')
    chart += base.mark_line(color=BRAND, strokeWidth=2).encode(x=x, y=alt.Y('prediction:Q', scale=y))
    if truth:
        chart += base.mark_line(color=INK, strokeWidth=2, strokeDash=[2, 3]).encode(x=x, y=alt.Y('truth:Q', scale=y))
    chart += base.mark_circle(size=90, opacity=0).encode(x=x, y=alt.Y('prediction:Q', scale=y), tooltip=tips)
    draw(chart + limit_line(), 340)
    st.caption('Green line: the estimate. Shaded: the likely range. Dashed line: your warning limit.'
               + (' Black dotted line: measured in the laboratory.' if truth else ''))
    if truth:
        table = past[['cycle', 'prediction', 'truth']].assign(difference=past['prediction'] - past['truth']).round(1)
        table.columns = ['Cycle', 'Estimated (%)', 'Measured (%)', 'Difference (points)']
        st.dataframe(table.iloc[::-1], hide_index=True, height=250)


# ---------- page 3: real homes ----------
def homes():
    title('Home batteries', 'Health measured from the normal daily use of a real home battery, with no special test.')
    start = home.loc[home['quarter'] == home['quarter'].iloc[0], 'capacity'].median()
    data = home.assign(health=home['capacity'] / start * 100)
    middle = data.groupby('quarter').agg(time=('time', 'median'), health=('health', 'median'), size=('health', 'size')).reset_index()
    middle = middle[middle['size'] >= 3]
    key_numbers([('Capacity lost', f'{100 - middle["health"].iloc[-1]:.0f}%', 'in about six years, one home in Germany'),
                 ('Difference from real tests', '1.4%', 'average of 7 capacity tests'),
                 ('Homes with an answer', '2 of 3', 'the third never gets nearly empty'),
                 ('First home AI model', '2.2 points', 'average error on 5 unseen homes, early result')])
    st.markdown('### Battery health since 2016')
    x = alt.X('time:T', title=None, axis=alt.Axis(format='%Y', tickCount='year'))
    y = alt.Y('health:Q', title='Health (%)', scale=alt.Scale(domain=[84, 102]), axis=alt.Axis(tickCount=6))
    chart = alt.Chart(data[data['health'].between(84, 102)]).mark_circle(color='#A9B8BD', size=20, opacity=.5).encode(x=x, y=y)
    chart += alt.Chart(middle).mark_line(color=BRAND, strokeWidth=2.5, point=alt.OverlayMarkDef(size=50, filled=True, color=BRAND)).encode(
        x=x, y=y, tooltip=[alt.Tooltip('quarter', title='Quarter'), alt.Tooltip('health', title='Health (%)', format='.1f'),
                           alt.Tooltip('size', title='Measurements')])
    draw(chart, 340)
    hidden = (~data['health'].between(84, 102)).sum()
    st.caption(f'Grey: one full discharge. Green: the middle value of three months. {hidden} measurements outside 84 to 102% are not shown.')
    st.markdown('### Data needed from a new battery')
    st.dataframe(pd.DataFrame([
        ['Voltage and current', 'At least every 5 minutes, without long gaps', 'To count the charge that comes out'],
        ['Deep discharges', 'Sometimes from full to nearly empty within a day', 'To see the whole capacity'],
        ['Battery details', 'Type, capacity when new, number of cells', 'To compare it with a new battery']],
        columns=['Data', 'What we need', 'Why']), hide_index=True)


# ---------- page 4: the model ----------
def model():
    title('Model performance', 'How close the estimates are, on 25 batteries that were kept apart until the final test.')
    error = (lab['prediction'] - lab['truth']).abs()
    mine = error.groupby(lab['cell']).mean().mean()
    key_numbers([('Average error', f'{mine:.2f} points', 'of battery health'),
                 ('Within 1 point', f'{(error <= 1).mean() * 100:.0f}%', 'of all estimates'),
                 ('Within 2 points', f'{(error <= 2).mean() * 100:.0f}%', 'of all estimates'),
                 ('Largest error', f'{error.max():.1f} points', f'battery {lab.loc[error.idxmax(), "cell"]}')])
    a, b = st.columns(2, gap='large')
    with a:
        st.markdown('### Estimated and measured health')
        axis = alt.Scale(domain=[78, 102])
        chart = alt.Chart(pd.DataFrame({'truth': [78, 102], 'prediction': [78, 102]})).mark_line(color='#9AA8AE', strokeDash=[4, 4]).encode(
            x=alt.X('truth:Q', scale=axis), y=alt.Y('prediction:Q', scale=axis))
        chart += alt.Chart(lab).mark_circle(color=BRAND, size=18, opacity=.35).encode(
            x=alt.X('truth:Q', title='Measured in the laboratory (%)', scale=axis, axis=alt.Axis(tickCount=6)),
            y=alt.Y('prediction:Q', title='Estimated (%)', scale=axis, axis=alt.Axis(tickCount=6)),
            tooltip=[alt.Tooltip('cell', title='Battery'), alt.Tooltip('cycle', title='Cycle'),
                     alt.Tooltip('truth', title='Measured (%)', format='.1f'), alt.Tooltip('prediction', title='Estimated (%)', format='.1f')])
        draw(chart, 330)
        st.caption('Each dot is one estimate. A perfect model would put every dot on the dashed line.')
    with b:
        st.markdown('### Compared with simpler methods')
        bars = pd.DataFrame({'method': ['This model', 'Battery age only', 'Always the average'], 'error': [round(mine, 2), 2.27, 3.37]})
        base = alt.Chart(bars).encode(y=alt.Y('method:N', title=None, sort=None, axis=alt.Axis(labelLimit=200, domain=False, ticks=False)),
                                      x=alt.X('error:Q', title='Average error (points, lower is better)', scale=alt.Scale(domain=[0, 4]), axis=alt.Axis(tickCount=4, format='.0f')))
        chart = base.mark_bar(size=34, cornerRadiusEnd=3).encode(color=alt.condition(alt.datum.method == 'This model', alt.value(BRAND), alt.value('#B9C6CA')))
        draw(chart + base.mark_text(align='left', dx=7, color=INK, fontSize=13).encode(text=alt.Text('error:Q', format='.2f')), 330)
        st.caption('The same 25 test batteries for all three.')
    st.markdown('### Method and limits')
    st.markdown('- **Data:** 124 lithium (LFP) laboratory cells. 74 for training, 25 for choosing the model and 25 for this final test.\n'
                '- **Model:** a support vector machine that reads the first half of one discharge: voltage, temperature and age.\n'
                '- **Limits:** it works for this type of cell in laboratory conditions. Home batteries need their own method, shown on the Home batteries page.')


pages = [st.Page(overview, title='All batteries', icon=':material/grid_view:', default=True),
         st.Page(battery, title='Battery report', icon=':material/battery_horiz_075:'),
         st.Page(homes, title='Home batteries', icon=':material/home:'),
         st.Page(model, title='Model performance', icon=':material/monitoring:')]
st.navigation(pages, position='top').run()

st.markdown('<div class="foot"><b>Research data, not a safety check.</b> If a battery is hot, swollen, leaking or smells, stop using it, keep away '
            'from it and call the installer.<br>Lab data: Severson et al., Nature Energy 2019. Home data: Figgener et al., Nature Energy 2024. '
            'Both CC BY 4.0.</div>', unsafe_allow_html=True)
