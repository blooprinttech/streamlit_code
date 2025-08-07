import pygsheets
import json
import os


import driver_setting_not_headless
from selenium.webdriver.common.by import By
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
import time
import pandas as pd
from prefect.runtime import flow_run, task_run
from datetime import datetime,timedelta
import numpy as np
import re
# from scrapper import helium10_sales_units_scrapper


def replace_page_number(text, new_number):
    # Create the replacement pattern
    replacement = f'page={new_number}'
    
    # Use re.sub to replace 'page=<number>' with 'page=new_number'
    new_text = re.sub(r'page=\d+', replacement, text)
    return new_text


def asns_scrap(search_keyword,no_of_pages,url_type="normal"):
    url = f"https://www.amazon.com/s?k={search_keyword}&crid=2DWL8YTIRS28Y&sprefix=plates%2Caps%2C448&ref=nb_sb_noss_1"
    asns = []
    if url_type =="normal":
        driver_manager = driver_setting_not_headless.WebDriverManager()
        time.sleep(2)
        driver = driver_manager.configure_driver()
        driver.get(url)
        time.sleep(2)
        driver.refresh()
        time.sleep(5)
        try:
            home_page = driver.find_element(By.CSS_SELECTOR, '[alt*="Sorry! Something went wrong on our end."]')
            home_page.click()
            time.sleep(2)
        except:
            pass
        try:
            text = "Go to the Amazon.in home page to continue shopping"
            go_back = driver.find_element(By.XPATH, f"//*[text()='{text}']")
            go_back.click()
            time.sleep(2)
        except:
            pass
        driver.get(url)
        time.sleep(2)
        try:
            next_css = f'[aria-label="Go to next page, page 2"]'
            driver.find_element(By.CSS_SELECTOR , next_css).click()
            current_url = driver.current_url
        except:
            pass
        driver.get(url)
        time.sleep(2)
        for x in range(1 , no_of_pages + 1):
            if x!=1:
                if no_of_pages > 50:
                    try:
                        modified_url = replace_page_number(text=current_url, new_number=x)
                        print(modified_url)
                        driver.get(modified_url)
                        time.sleep(5)
                    except:
                        print(f"Your requested number of pages have exceeded the available count of pages! The data is available till page : {x-1}")
                        break
                else:
                    try:
                        next_css = f'[aria-label="Go to next page, page {x}"]'
                        driver.find_element(By.CSS_SELECTOR , next_css).click()
                        # general.select_only_with_css_no_exception_handling(driver, next_css).click()
                        time.sleep(5)
                    except:
                        print(f"Your requested number of pages have exceeded the available count of pages! The data is available till page : {x-1}")
                        break
            ele_asns = driver.find_elements(By.CSS_SELECTOR , '[data-component-type="s-search-result"]')
            
            for i in range(len(ele_asns)):
                asn = ele_asns[i].get_attribute('data-asin')
                asns.append(asn)
            print(f"page {x} completed")
        print(len(asns))
    else:
        driver_manager = driver_setting_not_headless.WebDriverManager()
        driver = driver_manager.configure_driver()
        driver.get(url)
        time.sleep(2)
        driver.get(url)
        time.sleep(2)

        for i in range(1,no_of_pages +1):
            try:
                for i in range(3):
                    element = driver.find_element(By.CSS_SELECTOR, '.a-pagination')
                    time.sleep(2)
                    driver.execute_script("arguments[0].scrollIntoView(true);", element)
                    time.sleep(1)
            except:
                pass
            time.sleep(8)
            ele_asns=driver.find_elements(By.CSS_SELECTOR,'[id="gridItemRoot"] div > div')
            for i in range(len(ele_asns)):
                asn = ele_asns[i].get_attribute('data-asin')
                asns.append(asn) 

            try:   
                next_button=driver.find_element(By.CSS_SELECTOR,'[class="a-last"]')
                next_button.click()
                time.sleep(5)
            except:
                print(f"Your requested number of pages have exceeded the available count of pages! The data is available till page")
                break

            url=driver.current_url

    driver.quit()
    asns=[asn for asn in asns if asn is not None]
    return asns

