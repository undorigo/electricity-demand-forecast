import streamlit as st

def navigation():
    '''
    Function to customize navigation sidebar panel
    '''
    st.sidebar.page_link('app.py', label='🤦‍♂️ Welcome')
    st.sidebar.page_link('pages/Introduction.py', label= 'Intro')
    st.sidebar.page_link('pages/EDA.py', label='👀 Prediction')
    st.sidebar.page_link('pages/methodology.py', label=' 🎨Map viz')
    st.sidebar.page_link('pages/results.py', label=' 💡  Map viz')
    st.sidebar.page_link('pages/outlook.py', label=' 👓  Map viz')


