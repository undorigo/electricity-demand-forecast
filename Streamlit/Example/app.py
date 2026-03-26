import streamlit as st
import pandas as pd
from functions import navigation


st.set_page_config(
    page_title='Pokemon Streamlit Demo',
    page_icon=':smiley:',

)

navigation()

# Write a title/headers/text
st.title('Welcome to my Pokemon -  Streamlit Demo!')

st.markdown('Hi Test Phrase!!')
st.image('images/pokemon.png')


st.subheader('What are we going to do? ')
st.markdown('-EDA Visualizations / Data exploration \n - __Predictions if Pokemon legendary')
st.markdown('Find out Pokemon in the map')

# Save variables in the session state
st.session_state.df = pd.read_csv('data/pokemon.csv')
st.session_state.stats_cols = ['hit_points', 'attack', 'defense', 'sp_attack', 'sp_defense', 'speed']


