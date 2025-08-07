import streamlit as st
from scrapper import myntra_scrapper
import pandas as pd
import plotly.express as px
import analysis_function as f

st.set_page_config(layout="wide")
st.markdown("# Competition Analysis")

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

with st.container():
    keywords = st.text_input("Enter keywords to do competitive analysis (separated by commas)")

    if st.button('Submit'):
        if keywords:
            st.write(f"Submitted keywords are: {keywords}")
            list_of_keywords = [kw.strip() for kw in keywords.split(",")]

            progress_text = "Collecting Id's for the given keywords..."
            overall_progress = st.progress(0, text=progress_text)

            for i, keyword in enumerate(list_of_keywords):
                search_queries = [keyword]
                number_of_pages = 2  # Adjust the number of pages as needed
    
                # Collect Ids
                all_data = myntra_scrapper.get_myntra_ids(search_queries,  number_of_pages)
                st.write(f"Total data-id attributes found for '{keyword}': {len(all_data)}")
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
st.write(f"Total number of product IDs collected: {len(all_ids)}")

if len(all_ids) > 0:
    final_id_list = set(all_ids)  # Already unique

    if st.session_state['competitor_data'].empty:
        # Scrape data and store in session state
        with st.spinner("Scraping competitor data..."):
            st.session_state['competitor_data'] = myntra_scrapper.myntra_scrapper(final_id_list)
        st.success("Data scraping complete!")

    # Use a copy to avoid modifying session state directly
    competitor_data = st.session_state['competitor_data'].copy()        

    if not competitor_data.empty:
        # Data processing
        competitor_data['brand'] = competitor_data['brand_name']
        brand_level_data = competitor_data.copy()
        brand_level_data['highlights'] = brand_level_data['specifications'].apply(list_to_string)

        # Ensure 'myntra_id' and 'brand' are included
        required_columns = ['myntra_id', 'brand']
        for col in required_columns:
            if col in brand_level_data.columns and col not in brand_level_data.columns:
                brand_level_data[col] = competitor_data[col]


        # Display DataFrame
        st.dataframe(brand_level_data)        

        # Expand 'all_specs' into separate columns
        for index, row in brand_level_data.iterrows():
            specs = row['specifications']
            if isinstance(specs, dict):
                for key, value in specs.items():
                    if key not in brand_level_data.columns:
                        brand_level_data[key] = None
                    brand_level_data.at[index, key] = value

        # Calculate feature importance
        most_important_feature = {}
        feature_name = []
        feature_count = []
        for column in brand_level_data.columns:
            feature_name.append(column)
            feature_count.append(brand_level_data[column].count())
        most_important_feature['feature_name'] = feature_name
        most_important_feature['feature_count'] = feature_count
        important_features = pd.DataFrame(most_important_feature)
        important_features['feature_present_in_%_of_products'] = important_features['feature_count'] * 100 / important_features['feature_count'].max()
        filtered_important_features = important_features[important_features['feature_present_in_%_of_products'] >= 0]['feature_name'].tolist()


        # Ensure 'ids' is included in filtered features
        if 'myntra_id' not in filtered_important_features:
            filtered_important_features.append('myntra_id')

        final_scrapped_data = brand_level_data[filtered_important_features]
        final_scrapped_data = final_scrapped_data[final_scrapped_data['final_selling_price'] != ""]
        final_scrapped_data['final_selling_price'] = pd.to_numeric(final_scrapped_data['final_selling_price'], errors='coerce')

        # Drop rows where 'final_selling_price' is NaN, or handle them as needed
        final_scrapped_data = final_scrapped_data.dropna(subset=['final_selling_price'])
        final_scrapped_data['final_selling_price'] = final_scrapped_data['final_selling_price'].astype(float)

        min_price = final_scrapped_data['final_selling_price'].min()
        max_price = final_scrapped_data['final_selling_price'].max()            


        # Price and rating filters
        df_col1, df_col2, df_col3, df_col4 = st.columns(4)
        with df_col1:
            lower_price = st.number_input("Insert the min price", value=float(min_price), step=50.0)
        with df_col2:
            higher_price = st.number_input("Insert the max price", value=float(max_price), step=50.0)
        with df_col3:
            rating_count = st.number_input("Insert ratings_count", value=0, step=1)
      



        # Apply filters
        final_scrapped_data = final_scrapped_data[
            (final_scrapped_data['final_selling_price'] >= lower_price) &
            (final_scrapped_data['final_selling_price'] <= higher_price)
        ]
        final_scrapped_data['ratings_count'] = pd.to_numeric(final_scrapped_data['ratings_count'], errors='coerce').fillna(0).astype(int)
        final_scrapped_data = final_scrapped_data[final_scrapped_data['ratings_count'] >= int(rating_count)]




        # Metrics selection
        metrics = st.multiselect("Select metrics to filter", filtered_important_features)
        metric_to_filter = {}
        for metric in metrics:
            option_values = final_scrapped_data[metric].dropna().unique().tolist()
            metric_to_filter[metric] = option_values

        for key, value in metric_to_filter.items():
            selected_metric_col1, selected_metric_col2 = st.columns(2)
            with selected_metric_col1:
                selected_field_value = st.multiselect(f"Select values for {key}", value)
            with selected_metric_col2:
                typed_value = st.text_input(f"Search for {key}")

            if typed_value:
                typed_value = str(typed_value).lower()
                preselected_values = [str(v) for v in value if typed_value in str(v).lower()]
                selected_field_value.extend(preselected_values)
                selected_field_value = list(set(selected_field_value))

            selected_field_value = [str(i).lower() for i in selected_field_value]

            final_scrapped_data = final_scrapped_data[final_scrapped_data[key].astype(str).str.lower().isin(selected_field_value)]

        st.dataframe(final_scrapped_data)
        st.markdown("# Product Distributions")
        st.write(f"Total Product count: {len(final_scrapped_data)}")




        
        # Brand dominance analysis
        dominance_col1, dominance_col2 = st.columns(2)
        with dominance_col1:
            filter_out_less_product_count = st.number_input("Minimum product count to display (others will be grouped)", value=3, step=1)
            Brand_dominance = final_scrapped_data['brand_name'].value_counts().reset_index()
            Brand_dominance.columns = ['brand_name', 'count']
            Brand_dominance['Brand_type'] = Brand_dominance.apply(lambda row: row['brand_name'] if row['count'] >= filter_out_less_product_count else 'Others', axis=1)
            Brand_dominance_grouped = Brand_dominance.groupby('Brand_type')['count'].sum().reset_index()
            Brand_dominance_fig = px.pie(Brand_dominance_grouped, values='count', names='Brand_type',
                                         title=f"Brand Dominance in price range {lower_price} to {higher_price} with product count > {filter_out_less_product_count}",
                                         height=800, width=1200, template='presentation')
            st.plotly_chart(Brand_dominance_fig)
        with dominance_col2:
            with st.expander("See details of product counts"):
                st.dataframe(Brand_dominance)
            other_brands = Brand_dominance[Brand_dominance['Brand_type'] == 'Others']
            other_brands_list = other_brands['brand_name'].tolist()
            st.write(f"Brands grouped as 'Others': {', '.join(other_brands_list)}")
            rating_df = final_scrapped_data.groupby('brand_name').agg({"ratings_count": "sum", "myntra_id": "count"}).reset_index()
            rating_df = rating_df.rename(columns={'myntra_id': 'product_count'})
            rating_df = rating_df.sort_values(by='ratings_count', ascending=False).head(20)
            rating_pie = px.pie(rating_df, values='ratings_count', names='brand_name', custom_data=['product_count'],
                                height=600, width=1000, template='presentation')
            rating_pie.update_traces(hovertemplate='<b>%{label}</b><br>Ratings Count: %{value}<br>Product Count: %{customdata[0]}<extra></extra>')
            st.plotly_chart(rating_pie)


         # Price distribution and scatter plot
        with st.container():
            price_col1, price_col2 = st.columns(2)
            with price_col1:
                price_hist = px.histogram(final_scrapped_data, x='final_selling_price', nbins=10, height=800, width=1000,
                                          title='Distribution of final_selling_prices', color='brand_name',
                                          template='presentation')
                st.plotly_chart(price_hist)

            price_vs_ratings = final_scrapped_data.groupby('final_selling_price').agg({'ratings_count': 'sum', 'brand_name': lambda x: list(set(x)), 'myntra_id': 'count'}).reset_index()
            price_vs_ratings['brand_name'] = price_vs_ratings['brand_name'].apply(lambda x: ", ".join(x))
            with price_col2:
                rating_scatter = px.scatter(price_vs_ratings, x='final_selling_price', y='ratings_count',
                                            title='Final Selling Price vs Ratings Count',  labels={'final_selling_price': 'Final Selling Price', 'ratings_count': 'Ratings Count'},
                                            hover_data={'brand_name': True, 'myntra_id': True}, trendline="ols", size='myntra_id',
                                            width=800, height=600)
                rating_scatter.update_traces(
                    hovertemplate="<span style='font-size:16px'><b>Price: %{x}</b><br>"
                                  "<b>ratings_count: %{y}</b><br>"
                                  "<b>Brands: %{customdata[0]}</b><br>"
                                  "<b>Product Count: %{customdata[1]}</b><br></span>",
                    customdata=price_vs_ratings[['brand_name', 'myntra_id']]
                )
                st.plotly_chart(rating_scatter)    

        # Additional price range filter and brand distribution
        st.markdown("## Brand Distribution within Specific Price Range")
        pricing_col1, pricing_col2 = st.columns(2)
        with pricing_col1:
            lower_range = st.number_input(label="Enter lower price range for brand analysis", value=float(min_price), step=50.0)
        with pricing_col2:
            higher_range = st.number_input(label="Enter upper price range for brand analysis", value=float(max_price), step=50.0)
        brand_info = final_scrapped_data[
            (final_scrapped_data['final_selling_price'] >= lower_range) &
            (final_scrapped_data['final_selling_price'] <= higher_range)
        ]
        brand_info = brand_info.groupby('brand_name').agg({"myntra_id": "count"}).rename(columns={"myntra_id": "count_of_products"}).reset_index()
        brand_presence_with_count_of_ids = px.pie(brand_info, values='count_of_products', names='brand_name',
                                                  title=f"Brand Presence with Product Count in Price Range {lower_range} to {higher_range}",
                                                  template='presentation')
        st.plotly_chart(brand_presence_with_count_of_ids)


       # Brand and feature analysis
        rating_df = final_scrapped_data.groupby('brand_name').agg({"ratings_count": "sum"}).reset_index()
        brand_filtered = rating_df['brand_name'].tolist()
        all_description_filter = list(set(filtered_important_features).difference(set(competitor_data.columns.tolist())))
        filter_col1, filter_col2 = st.columns(2)
        with filter_col1:
            # **Updated Code to Select All Brands by Default**
            # selected_brand = st.multiselect("Select brand names", brand_filtered, default=brand_filtered)
            selected_brand = st.multiselect("Select brand names", brand_filtered)
        features_to_analyze = final_scrapped_data[
            (final_scrapped_data['brand_name'].isin(selected_brand)) &
            (final_scrapped_data['final_selling_price'] >= lower_price) &
            (final_scrapped_data['final_selling_price'] <= higher_price)
        ]
        all_description_filter.extend(['brand_name', 'myntra_id', 'image-0'])

        feature_df = features_to_analyze[all_description_filter]

        features_after_not_unique = [description for description in feature_df if feature_df[description].nunique() > 0]
        with filter_col2:
            features_after_not_unique_filtered = st.multiselect("Select Features for comparison", features_after_not_unique)

        for fe in features_after_not_unique_filtered:
            if (fe not in ['brand_name', 'myntra_id']) and ('warranty' not in fe.lower()):
                feature_col1, feature_col2 = st.columns(2)
                with feature_col1:
                    st.markdown(f"##### Comparison for {fe}")
                    feature_df_temp = feature_df[features_after_not_unique]
                    feature_df_temp_grouped = feature_df_temp.groupby(['brand_name', fe]).agg({"myntra_id": ["count", list], 'image-0': list}).reset_index()
                    feature_df_temp_grouped.columns = ['brand_name', fe, 'product_count', 'myntra_id_list', 'image-0']
                    feature_df_temp_grouped['image-0'] = feature_df_temp_grouped['image-0'].apply(lambda x: x[0] if x else None)
                    st.dataframe(feature_df_temp_grouped, column_config={
                        "image-0": st.column_config.ImageColumn("Image")
                    })

                with feature_col2:
                    fe_distribution = final_scrapped_data[fe].value_counts().reset_index()
                    fe_distribution.columns = [fe, 'count']
                    fe_distribution_pie = fe_distribution.sort_values(by='count', ascending=False).head(10)
                    fe_fig = px.pie(fe_distribution_pie, values='count', names=fe, title=f'Feature Importance of {fe} in Market',
                                    template='presentation')
                    st.plotly_chart(fe_fig)
                with st.expander(f"Click for all feature comparison for {fe}"):
                    final_myntra_id_list = sum(feature_df_temp_grouped[ 'myntra_id_list'], [])
                    final_id = final_scrapped_data[final_scrapped_data['myntra_id'].isin(final_myntra_id_list)]
                    final_id1 = final_id.dropna(how='all', axis=1)
                    final_id1 = final_id1.set_index('myntra_id')
                    final_id2 = final_id1.transpose()
                    if 'image-0' in final_id2.index:
                        img_row = final_id2.loc['image-0']
                        final_id2 = final_id2.drop('image-0')
                        final_id2 = pd.concat([img_row.to_frame().T, final_id2])

                    # Render image links correctly in the DataFrame
                    def render_cell(x):
                        if isinstance(x, str) and x.startswith('http'):
                            return f'<a href="{x}" target="_blank"><img src="{x}" width="100"></a>'
                        else:
                            return x

                    final_id2_html = final_id2.applymap(render_cell)
                    final_id2_html_str = final_id2_html.to_html(escape=False)
                    st.markdown(final_id2_html_str, unsafe_allow_html=True)

else:
    st.info("No product IDs collected yet. Please enter keywords and click Submit.")
