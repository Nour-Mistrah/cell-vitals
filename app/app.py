# app/app.py
# Cell-vitals: shows saved results only. The app trains nothing.
# Use:  streamlit run app/app.py
import os
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
LIKELY = 2              # 98% of the answers in the final test were within 2 points

st.set_page_config(page_title='Cell-vitals', page_icon='🔋', layout='wide')

lab = pd.read_parquet(f'{HERE}/svr_test.parquet').sort_values(['cell', 'cycle'])
home = pd.read_parquet(f'{HERE}/home_15_capacity.parquet').sort_values('time')
left = {}
for level in [95, 90]:                                  # cycles left: shown only if the files are here
    path = f'{HERE}/cycles_left_{level}.parquet'
    if os.path.exists(path):
        left[level] = pd.read_parquet(path).set_index('cell')


def show_health(value):
    # the model never saw a battery below 80%
    return '80% or less' if value <= 80.5 else f'{value:.0f}%'


def show_range(value):
    low = max(value - LIKELY, 80)
    high = min(value + LIKELY, 100)
    return '82% or less' if value <= 80.5 else f'{low:.0f} to {high:.0f}%'


def cycles_left(cell, cycle):
    # the newest prediction made at or before this cycle, minus the cycles used since then
    for level in [90, 95]:
        if level in left and cell in left[level].index:
            r = left[level].loc[cell]
            if r['cycle'] <= cycle:
                return f"about {max(r['predicted'] - (cycle - r['cycle']), 0):.0f}"
    return '-'


# sidebar
st.sidebar.title('🔋 Cell-vitals')
page = st.sidebar.radio('Page', ['Which batteries to check', 'One battery', 'Real homes'])
limit = st.sidebar.slider('Warn me below this health (%)', 82, 95, 90)
st.sidebar.warning('Research data, not a safety check. If a battery is hot, swollen, leaking or smells, '
                   'stop using it and call the installer.')

if page == 'Which batteries to check':
    st.title('Which batteries to check')
    st.write('25 lab batteries that the model had never seen. Choose a moment of their life.')
    today = st.slider('Cycles used so far', 50, 1500, 500, step=50)

    now = lab[lab['cycle'] <= today].groupby('cell').tail(1).copy()
    finished = lab.groupby('cell')['cycle'].max()
    now['finished'] = now['cell'].map(finished) < today
    active = now[~now['finished']].sort_values('prediction')
    check = active[active['prediction'] < limit]
    fine = active[active['prediction'] >= limit]

    a, b, c = st.columns(3)
    a.metric('⚠️ Check first', len(check))
    b.metric('✅ OK', len(fine))
    c.metric('🏁 Already at the end of life', int(now['finished'].sum()))

    for title, group in [(f'⚠️ Check first (below {limit}%)', check), ('✅ OK', fine)]:
        st.subheader(title)
        if len(group) == 0:
            st.write('None at this moment.')
            continue
        st.dataframe(pd.DataFrame({
            'Battery': group['cell'],
            'Health now': group['prediction'].map(show_health),
            'Likely between': group['prediction'].map(show_range),
            'Cycles left until 80%': [cycles_left(r.cell, r.cycle) for r in group.itertuples()],
        }), hide_index=True)
    st.caption('Health = the charge a battery can hold now, compared with a new one. '
               'Cycles left are estimated when health reaches 95% and 90%.')

elif page == 'One battery':
    st.title('One battery')
    cell = st.selectbox('Battery', sorted(lab['cell'].unique()))
    one = lab[lab['cell'] == cell]
    cycle = st.select_slider('Cycles used so far', options=list(one['cycle']), value=one['cycle'].iloc[len(one) // 2])
    past = one[one['cycle'] <= cycle]
    value = past['prediction'].iloc[-1]

    a, b, c = st.columns(3)
    a.metric('Health now', show_health(value))
    b.metric('Likely between', show_range(value))
    c.metric('Cycles left until 80%', cycles_left(cell, cycle))
    if value < limit:
        st.error(f'⚠️ Check this battery: its health is below {limit}%.')
    else:
        st.success(f'✅ OK: its health is at least {limit}%.')

    truth = st.checkbox('Show the health measured in the lab')
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.fill_between(past['cycle'], past['prediction'] - LIKELY, past['prediction'] + LIKELY,
                    color='#2a78d6', alpha=0.15, label='likely range')
    ax.plot(past['cycle'], past['prediction'], '.', color='#2a78d6', label='estimated')
    if truth:
        ax.plot(past['cycle'], past['truth'], color='black', label='measured in the lab')
    ax.axhline(limit, color='#d03b3b', linestyle='--', linewidth=1, label=f'warning ({limit}%)')
    ax.set_xlabel('Cycles')
    ax.set_ylabel('Health (%)')
    ax.set_ylim(76, 102)
    ax.legend(loc='lower left')
    st.pyplot(fig)

else:
    st.title('Real homes')
    st.write('Lab batteries are easy: every discharge is the same. This is a real home battery in Germany (LFP, 195 Ah), '
             'measured from its normal daily use.')
    start = home.loc[home['quarter'] == home['quarter'].iloc[0], 'capacity'].median()
    middle = home.groupby('quarter').agg(time=('time', 'median'), capacity=('capacity', 'median'), size=('capacity', 'size'))
    middle = middle[middle['size'] >= 3]
    latest = middle['capacity'].iloc[-1] / start * 100

    a, b, c = st.columns(3)
    a.metric('Health in 2016', '100%', help='The start of the recording. The battery was already about one year old.')
    b.metric('Health at the end of 2022', f'{latest:.0f}%')
    c.metric('Average error against real tests', '1.4%', help='7 capacity tests in 2 homes, 2.8% at most')

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(home['time'], home['capacity'] / start * 100, '.', color='lightgray', label='one full discharge')
    ax.plot(middle['time'], middle['capacity'] / start * 100, 'o-', color='#2a78d6', label='middle value of 3 months')
    ax.set_ylim(76, 104)
    ax.set_ylabel('Health since 2016 (%)')
    ax.legend(loc='lower left')
    st.pyplot(fig)

    st.subheader('What to know before trusting it')
    st.markdown('- It works only if the battery sometimes goes from **full to nearly empty** and the recording has no long gaps.\n'
                '- It worked in **2 of the 3 homes** we checked against real tests. The third never gets nearly empty, so it has no answer.\n'
                '- The lab model on the other pages **cannot be used** for home batteries.\n'
                '- It cannot say how many cycles are left at home, and it does not detect faults.')
    st.caption('Data: Figgener et al., Nature Energy (2024), CC BY 4.0.')

st.divider()
st.caption('Lab data: Severson et al., Nature Energy (2019), CC BY 4.0. Research data, not a safety check.')
