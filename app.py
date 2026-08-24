import os
import streamlit as st
from scraper import scrape_html, scrape_url
from healer import SelfHealer

st.set_page_config(page_title='ScrapeShield', page_icon='🛡️', layout='wide')
st.title('🛡️ ScrapeShield')
st.caption('The self-healing web scraper — detect, repair, validate, continue.')

if 'version' not in st.session_state: st.session_state.version = 1
if 'rules' not in st.session_state:
    st.session_state.rules = {'product':'.product-name','price':'.price','rating':'.rating','availability':'.availability'}
if 'history' not in st.session_state: st.session_state.history = []
if 'last_result' not in st.session_state: st.session_state.last_result = None

with st.sidebar:
    st.header('Demo Controls')
    st.session_state.version = st.radio('Target website version',[1,2],index=st.session_state.version-1)
    st.divider(); st.write('Current selectors')
    for f,s in st.session_state.rules.items(): st.code(f'{f}: {s}')
    st.info('Version 2 simulates a website redesign.')

c1,c2,c3=st.columns(3)
c1.metric('Website version',f"V{st.session_state.version}")
c2.metric('Successful repairs',sum(x['success'] for x in st.session_state.history))
c3.metric('Repair attempts',len(st.session_state.history))

st.subheader('1. Scrape the target')
path=os.path.join('demo_site',f'version{st.session_state.version}.html')
html=open(path,encoding='utf-8').read()
if st.button('🚀 Run scraper',type='primary',use_container_width=True):
    st.session_state.last_result=scrape_html(html,st.session_state.rules)
result=st.session_state.last_result

if result:
    st.subheader('2. Extraction result')
    if result['healthy']:
        st.success(f"🟢 Scraping healthy — {result['count']} product(s) extracted.")
        st.dataframe(result['rows'],use_container_width=True)
    else:
        st.warning('⚠️ Structure change detected. Broken fields: '+', '.join(result['broken_fields']))
        st.subheader('3. 🤖 Self-healing engine')
        if st.button('🧠 Repair scraper automatically',use_container_width=True):
            healer=SelfHealer(); repairs={}
            for field in result['broken_fields']:
                old=st.session_state.rules[field]
                st.write(f'Analyzing **{field}** — old selector `{old}`')
                r=healer.repair_selector(html,field,old)
                if r['success']:
                    repairs[field]=r['selector']
                    st.write(f"✓ Candidate `{r['selector']}` — {r['method']} — confidence {r['confidence']}")
                else: st.write(f"✗ Could not repair {field}: {r['reason']}")
            for field,new in repairs.items():
                old=st.session_state.rules[field]
                st.session_state.rules[field]=new
                st.session_state.history.append({'field':field,'old':old,'new':new,'success':True})
            if repairs:
                validation=scrape_html(html,st.session_state.rules)
                if validation['healthy']:
                    st.success('🔧 Repair successful — validation passed. The scraper healed itself.')
                    st.session_state.last_result=validation
                    st.dataframe(validation['rows'],use_container_width=True)
                else: st.error('Repair was not fully successful.')
            else: st.error('No repair could be validated.')

st.divider(); st.subheader('Repair history')
st.dataframe(st.session_state.history,use_container_width=True) if st.session_state.history else st.caption('No repairs yet.')

st.divider(); st.subheader('🌐 Try a real webpage')
st.caption('Optional. Some sites block automated requests; use the local demo for judging.')
url=st.text_input('Public URL')
if st.button('Scrape URL'):
    try:
        r=scrape_url(url,st.session_state.rules)
        if r['healthy']:
            st.success(f"🟢 Extracted {r['count']} record(s)."); st.dataframe(r['rows'],use_container_width=True)
        else: st.warning('Page fetched, but saved selectors did not match.')
    except Exception as e: st.error(f'Could not scrape this URL: {e}')

st.caption('ScrapeShield MVP • Bright Data Into the Scrape-Verse hackathon')
