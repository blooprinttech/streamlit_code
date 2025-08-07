import concurrent.futures
import json
import random
import time

import httpx
import pandas as pd
from bs4 import BeautifulSoup
from prefect import flow
from prefect.runtime import flow_run
from selenium.webdriver.common.by import By

import driver_setting_not_headless as driver_setting
from piTask import general


def generate_flow_name():
    flow_name = flow_run.flow_name
    parameters = flow_run.parameters
    spreadsheet_url = parameters['spreadsheet_url']
    return f"{flow_name}-{spreadsheet_url}"


def myntra_response(id):
    url = f"https://www.myntra.com/headphones/jbl/jbl-black-c50hi-m-in-ear-headphones-with-mic-jblc50hiblk/{id}/buy"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    }
    response = httpx.get(url, headers=headers)
    return response.text


def convert_to_json(text):
    soup = BeautifulSoup(text, 'html.parser')
    script_tag = soup.find_all('script')
    for i in range(len(script_tag)):
        try:
            script_content = script_tag[i].string
            start_index = script_content.find('{')
            end_index = script_content.rfind('}') + 1
            json_data = script_content[start_index:end_index]
            parsed_data = json.loads(json_data)
        except:
            pass
    return parsed_data


def data_cleaning(string):
    string = string.replace("</b>", "").replace("<br><br>", ", ").replace("<b>", ", ").replace(":<br>", ": ").replace("<br>", ", ").replace(", ,", ",").replace("<p>", "").replace("</p>", "").replace("<ul>", "").replace("<li>", "").replace("</li>", "").replace("</ul>", "")
    return string


def image_link(parsed_data):
    all_images = []
    try:
        images = parsed_data["pdpData"]["media"]["albums"][0]["images"]
        for image in images:
            all_images.append(image['src'].replace('($height)', '720').replace('($qualityPercentage)', '90').replace('($width)', '540'))
    except:
        pass
    return all_images


def brand_name(parsed_data):
    brand_name = parsed_data["pdpData"]["brand"]["name"]
    return brand_name


def product_name(parsed_data):
    product_name = parsed_data["pdpData"]["name"]
    return product_name


def rating(parsed_data):
    try:
        rating = parsed_data["pdpData"]["ratings"]["averageRating"]
        rating = round(rating, 1)
    except:
        rating = "Not Available"
    return rating


def rating_count(parsed_data):
    try:
        rating_count = parsed_data["pdpData"]["ratings"]["totalCount"]
    except:
        rating_count = "Not Available"
    return rating_count


def final_selling_price(parsed_data):
    oos = parsed_data["pdpData"]["flags"]["outOfStock"]
    if not oos:
        final_selling_price = parsed_data["pdpData"]["price"]["discounted"]
    else:
        final_selling_price = "OOS"
    return final_selling_price


def mrp(parsed_data):
    mrp = parsed_data["pdpData"]["price"]["mrp"]
    return mrp


def colours(parsed_data):
    try:
        colours = len(parsed_data["pdpData"]["colours"])
    except:
        colours = 1
    return colours


def sizes(parsed_data):
    try:
        sizes = len(parsed_data["pdpData"]["sizes"])
    except:
        sizes = 1
    return sizes


def specifications(parsed_data):
    specifications = parsed_data["pdpData"]["articleAttributes"]
    return specifications


def product_details_(parsed_data):
    product_details_list = parsed_data["pdpData"]["productDetails"]
    product_details_dict = {}
    for product_detail in product_details_list:
        product_details_dict[product_detail["title"]] = data_cleaning(product_detail["description"])
    return product_details_dict


def seller_name(parsed_data):
    try:
        seller_name = parsed_data["pdpData"]["selectedSeller"]["sellerName"]
    except:
        seller_name = ""
    return seller_name


def myntra_scrapping(myntra_id):
    try:
        text = myntra_response(myntra_id)
        parsed_data = convert_to_json(text)
        product_details = {}
        product_details["Myntra ID"] = myntra_id
        images = image_link(parsed_data)
        for index in range(len(images)):
            product_details[f"Image-{index}"] = images[index]
        product_details["Brand Name"] = brand_name(parsed_data)
        product_details["Product Name"] = product_name(parsed_data)
        product_details["Rating"] = rating(parsed_data)
        product_details["Ratings Count"] = rating_count(parsed_data)
        product_details["Final Selling Price"] = final_selling_price(parsed_data)
        product_details["MRP"] = mrp(parsed_data)
        product_details["Colour Count"] = colours(parsed_data)
        product_details["Size Count"] = sizes(parsed_data)
        product_details["More Information"] = f"Product Code : {myntra_id}"
        product_details["Manufacturer Details"] = parsed_data["pdpData"].get("manufacturer")
        product_details["Country of Origin"] = parsed_data["pdpData"].get("countryOfOrigin")
        product_details_dict = product_details_(parsed_data)
        product_details["Product Details"] = product_details_dict
        for key, value in product_details_dict.items():
            product_details[key] = value
        specifications_dict = specifications(parsed_data)
        product_details["Specifications"] = specifications_dict
        for key, value in specifications_dict.items():
            product_details[key] = value
        product_details["Seller Name"] = seller_name(parsed_data)
        return product_details
    except Exception as e:
        print(f"An error occured for {myntra_id}")
        print(e)


def get_myntra_ids(url, no_of_pages):
    myntra_ids = []
    driver = driver_setting.WebDriverManager().configure_driver()
    driver.get(url)
    
    for page in range(1, no_of_pages+1):
        print(f"Page number {page}")
        all_items = driver.find_elements(By.CSS_SELECTOR, '[class="product-base"]')
        ids = [item.get_attribute("id") for item in all_items] 
        myntra_ids.extend(ids)
        next = driver.find_element(By.CSS_SELECTOR, '[class="pagination-next"]')
        next.click()
        time.sleep(2)
    driver.quit()
    return myntra_ids


def myntra_scrapper(myntra_ids):
    myntra_ids = [myntra_id for myntra_id in myntra_ids if myntra_id != ""]
    max_concurrent_requests = random.randint(30, 40)
    with concurrent.futures.ThreadPoolExecutor(max_concurrent_requests) as executor:
        results = list(executor.map(myntra_scrapping, myntra_ids))
    results = [result for result in results if result is not None]
    if results:
        df = pd.DataFrame(results)
        df.columns = df.columns.str.lower().str.replace(" ", "_")
    else:
        df = pd.DataFrame()
    return df

def get_myntra_ids(search_keyword, no_of_pages):
    url = f"https://www.myntra.com/{search_keyword}"
    myntra_ids = []
    driver = driver_setting.WebDriverManager().configure_driver()
    driver.get(url)
    time.sleep(5)
    for page in range(1, no_of_pages+1):
        print(f"Page number {page}")
        all_items = driver.find_elements(By.CSS_SELECTOR, '[class="product-base"]')
        ids = [item.get_attribute("id") for item in all_items] 
        myntra_ids.extend(ids)
        next = driver.find_element(By.CSS_SELECTOR, '[class="pagination-next"]')
        next.click()
        time.sleep(2)
    driver.quit()
    return myntra_ids