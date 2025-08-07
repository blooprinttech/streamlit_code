import streamlit as st
from scrapper import amazon_scrapper, myntra_scrapper ,amazon_fast_scrapper_selenium
import pandas as pd
import plotly.express as px
import analysis_function as f
from scrapper import fk_scrapper_functions as sc
from scrapper import flipkart_json_scrapper_with_all_specifications as fk_scrapper
from scrapper.all_fsn_list import collect_all_data_ids
from piTask import general
import data_processing 
import importlib
importlib.reload(data_processing)


st.set_page_config(layout="wide")
st.markdown("# Market Research")

def list_to_string(x):
    if isinstance(x, list):
        return ', '.join(map(str, x))
    elif pd.isnull(x):  # Handle NaN values if any
        return ''
    else:
        return str(x)


if 'all_ids' not in st.session_state:
    st.session_state['all_ids'] = []
if 'competitor_data' not in st.session_state:
    st.session_state['competitor_data'] = pd.DataFrame()
if 'selected_option' not in st.session_state:
    st.session_state['selected_option'] = ""   

with st.container():
    # Add buttons to the columns 
    st.write("Please select Platform.")
    outer_col1, outer_col2 , outer_col3 = st.columns(3)
    with outer_col1:
        inner_col1, inner_col2, inner_col3 = st.columns(3)  # Create 3 columns for buttons
        
        with inner_col1:
            if st.button("Flipkart"):
                st.session_state['selected_option'] = "Flipkart"
        
        # with inner_col2:
        #     if st.button("Myntra"):
        #         st.session_state['selected_option'] = "Myntra"
        
        # with inner_col3:
        #     if st.button("Amazon"):
        #         st.session_state['selected_option'] = "Amazon"

    # Display what is selected
    if st.session_state['selected_option']:
      st.write(f"You selected: {st.session_state['selected_option']}")
    else:
        st.write("Please select an option.")

    keywords = st.text_input("Enter keywords to do competitive analysis (separated by commas)")

    if st.button('Submit'): 
        if keywords:
            st.write(f"Submitted keywords are: {keywords}")
            list_of_keywords = [kw.strip() for kw in keywords.split(",")]

            progress_text = "Collecting Id's for the given keywords..."
            overall_progress = st.progress(0, text=progress_text)

            for i, keyword in enumerate(list_of_keywords):
                search_queries = [keyword]
                start_page = 1
                number_of_pages = 25  # Adjust the number of pages as needed

                if st.session_state['selected_option'] == "Myntra" : 
                    # Collect Ids
                    all_data = myntra_scrapper.get_myntra_ids(search_queries,  number_of_pages)
                    # st.write(f"Total data-id attributes found for '{keyword}': {len(all_data)}")
                    # Create DataFrame
                    df = pd.DataFrame(all_data, columns=['data_id'])

                elif st.session_state['selected_option'] == "Flipkart" : 
                    # Collect FSNs
                    all_data = collect_all_data_ids(search_queries, start_page, number_of_pages)
                    # st.write(f"Total data-id attributes found for '{keyword}': {len(all_data)}")

                    # Create DataFrame
                    df = pd.DataFrame(all_data, columns=['search_query', 'position', 'page_no', 'data_id'])

                else:
                    # Collect ASINs
                    all_data = amazon_scrapper.asns_scrap(search_queries, number_of_pages) 

                    # st.write(f"Total data-id attributes found for '{keyword}': {len(all_data)}")
                    # Create DataFrame
                    df = pd.DataFrame(all_data, columns=['data_id'])
                # Get unique FSNs and update session state
                new_ids = list(set(df['data_id'].tolist()))
                st.session_state['all_ids'].extend(new_ids)
                # Remove duplicates
                st.session_state['all_ids'] = list(set(st.session_state['all_ids']))

                # Update progress
                overall_progress.progress((i + 1) / len(list_of_keywords), text=f"{progress_text} ({i + 1}/{len(list_of_keywords)})")

            overall_progress.progress(1.0, text="IDS collection complete!")
        else:
            st.warning("Please enter at least one keyword.")
    else:
        st.info("Enter keywords and click 'Submit' to begin.")        

all_ids = st.session_state['all_ids']



if len(all_ids) > 0:
    # final_id_list = new_ids
    if st.session_state['selected_option'] == 'Myntra' :
        if st.session_state['competitor_data'].empty:
        
            # Scrape data and store in session state
            with st.spinner("Scraping competitor data..."):
                    st.session_state['competitor_data'] = myntra_scrapper.myntra_scrapper(new_ids)
            st.success("Data scraping complete!")

        competitor_data = st.session_state['competitor_data'].copy() 
        data_processing.analyze_competitor_data(competitor_data, 'brand_name', 'final_selling_price', 'myntra_id' ,'specifications' , 'ratings_col' , 'img_col')

    elif st.session_state['selected_option'] == 'Flipkart' :
        if st.session_state['competitor_data'].empty:
            
     
            # Scrape data and store in session state
            with st.spinner("Scraping competitor data..."):
                    st.session_state['competitor_data'] = fk_scrapper.scrape_all_fsns(new_ids)
            st.success("Data scraping complete!")

        competitor_data = st.session_state['competitor_data'].copy() 
        data_processing.fk_analyze_competitor_data(competitor_data)
    else :
        if st.session_state['competitor_data'].empty:
        
            # Scrape data and store in session state
            with st.spinner("Scraping competitor data..."):
                    st.session_state['competitor_data'] = amazon_fast_scrapper_selenium.amazon_scrapper(new_ids)
            st.success("Data scraping complete!")

        competitor_data = st.session_state['competitor_data'].copy() 
        data_processing. analyze_competitor_data(competitor_data, 'brand_name', 'price', 'asin' ,'description_data' , 'number_of_rating' , 'image_link')


else:
    st.info("No product IDs collected yet. Please enter keywords and click Submit.")




















