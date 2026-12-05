import re
import time
from selenium import webdriver
from selenium.common.exceptions import (
    ElementNotInteractableException,
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support.ui import Select, WebDriverWait 

def extract_rating(card):
    selectors = [
        ("span.a-icon-alt", "textContent"), 
        ("[area-label*='out of 5 stars']", "area-label"),
    ]
    for selector, attr in selectors:
        try:
            el = card.find_element(By.CSS_SELECTOR, selector)
            raw_text = (el.get_attribute(attr) or el.text or "").strip()
            match = re.search(r"(\d+(?:\.\d+)?)\s*out of 5", raw_text, re.IGNORECASE)
            if match:
                return float(match.group(1))
        except NoSuchElementException:
            continue
        return None

def extract_price(card):
    selectors = [
        ("span.a-price-whole", "textContent"),
        ("span.a-price span.a-offscreen", "textContent"),
    ]
    for selector, attr in selectors:
        try:
            el = card.find_element(By.CSS_SELECTOR, selector)
            raw_text = (el.get_attribute(attr) or el.text or "").strip()
            cleand = re.sub(r"[^\d.]", "", raw_text)
            if cleand:
                return float(cleand)
        except (NoSuchElementException, ValueError):
            continue
    return None

def select_size(driver, size, timeout=15):
    if not size:
        return True
    target = size.strip().lower()
    wait = WebDriverWait(driver, timeout)
    wait.until(EC.presence_of_element_located((By.ID, "productTitle")))
    swatch_containers = [
        "#inline-twister-raw-size_name LI",
        "#variation_size_name LI",
        "LI[id^='size_name_']",
    ]
    for css in swatch_containers:
        items = driver.find_elements(By.CSS_SELECTOR, css)
        for item in items:
            raw_text = (item.text or "").strip()
            if not raw_text:
                try:
                    raw_text = (
                        item.find_element(
                            By.CSS_SELECTOR, ".swatch-title-text-display, button"
                        ).get_attribute("textContent")
                        or ""
                    ).strip()
                except NoSuchElementException:
                    continue
            label = raw_text.splitlines()[0].strip().lower()
            if label != target:
                continue
            item_classes = (item.get_attribute("class") or ()).lower()
            if "unavailable" in item_classes:
                print(f"Size '{size}' is currently unavailable.")
                return False
            clickable = item
            for sub_sel in ("button", "span.a-button-text", "input"):
                try:
                    btn = item.find_element(By.CSS_SELECTOR, sub_sel)
                    if btn.is_displayed():
                        clickable = btn
                        break 
                except NoSuchElementException:
                    continue
            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", clickable
            )
            clickable.click()
            time.sleep(1.5)
            print(f"Selected size: {size}")
            return True
    try:
        select_el = driver.find_element(By.ID, "native_dropdown_selected_size_name")
        dropdown = Select(select_el)
        for option in dropdown.options:
            opt_text = option.text.strip()
            if opt_text.lower() == target:
                if "unavailable" in (option.get_attribute("class") or "").lower():
                    print(f"Size '{size}' is currently unavailable.")
                    return False
                try:
                    dropdown.select_by_visible_text(opt_text)
                except ElementNotInteractableException:
                    trigger = wait.until(
                        EC.element_to_be_clickable(
                            (By.ID, "dropdown_selected_size_name")
                        )
                    )
                    trigger.click()
                    popover_opt = wait.until
                    (
                        EC.element_to_be_clickable(
                            (By.XPATH, 
                            f"//a[starts-with(@id, 'native_size_name_') and normalize-space()='{opt_text}']",
                            )
                        )
                    )
                    popover_opt.click()
                time.sleep(1.5)
                print(f"Selected size: {size}")
                return True
    except NoSuchElementException:
        pass
    print(f"Size '{size}' was not found on this product page.")
    return False

def add_to_cart(driver, timeout=15):
    wait = WebDriverWait(driver, timeout)
    locators = [
        (By.ID, "add-to-cart-button"),
        (By.CSS_SELECTOR, "input[name='submit.add-to-cart']"),
        (By.ID, "add-to-cart-button-ubb"),
    ]
    for attempt in range(3):
        for locator in locators:
            try:
                btn = wait.until(EC.element_to_be_clickable(locator))
                driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});", btn
                )
                btn.click()
                try:
                    WebDriverWait(driver, 5).until(
                        EC.any_of(
                            EC.visibility_of_elements_located(
                                (By.ID, "natc_SMART_wagon_conf_msg_success")
                            ),
                            EC.visibility_of_elements_located(
                                (By.ID, "attach-added-to-cart-message")
                            ),
                            EC.visibility_of_elements_located(
                                (By.ID, "sw-atc-details-single-container")
                            ),
                        )
                    )
                except TimeoutException:
                    pass
                print("clicked 'add to cart'.")
                return True
            except StaleElementReferenceException:
                time.sleep(1)
                break
            except TimeoutException:
                continue
        print("Could not find a clickable 'Add To Cart' button.")
        return False

def sort_by_customer_review(driver, timeout=8):
    try:
        wait = WebDriverWait(driver, timeout)
        dropdown_btn = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "span.a-button-dropdown, #a-autoid-0-announce")
            )
        )
        dropdown_btn.click()

        review_option = wait.until(
            EC.element_to_be_clickable(
                (
                    By.XPATH,
                    "//a[contains(@id, 's-result-sort-select')"
                    "and contains(., 'Avg. Customer Review')]",
                )
            )
        )
        review_option.click()
        time.sleep(2)
        print("Sorted results by: Avg. Customer Review")
        return True
    except TimeoutException:
        print("Could not apply sort dropdown: Continuing with default order.")
        return False

def find_and_pick_blue_shirt(
    driver,
    search_query="blue shirt",
    size=None,
    min_rating=4.5,
    max_price=1500,
    sort_high_rating_first=True,
    timeout=15
):
    wait = WebDriverWait(driver, timeout)
    driver.get("https://www.amazon.in/")
    search_box = wait.until(
        EC.element_to_be_clickable((By.ID, "twotabsearchtextbox"))
    )
    search_box.click()
    search_box.clear()
    search_box.send_keys(search_query)
    search_box.send_keys(Keys.ENTER)
    result_locator = (By.CSS_SELECTOR, "div[data-component-type='s-search-result']")
    wait.until(EC.visibility_of_element_located(result_locator))
    
    if sort_high_rating_first:
        sort_by_customer_review(driver)
        wait.until(EC.visibility_of_element_located(result_locator))

    for _ in range(3):
        driver.execute_script("window.scrollBy(0, 700);")
        time.sleep(0.9)
        cards = driver.find_elements(*result_locator)
        for card in cards:
            rating = extract_rating(card)
            price = extract_price(card)
            if rating is None or price is None:
                continue
            if not (rating > min_rating and price < max_price):
                continue
            try:
                title = card.find_element(By.CSS_SELECTOR, "h2").text.strip()
                link = card.find_element(
                    By.CSS_SELECTOR, "h2 a, a.a-link-normal.s-no-outline"
                )
            except NoSuchElementException:
                continue
            print(f"Matched Product:{title}")
            print(f"Rating: {rating} | Price: ₹{price:.0f}")
            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", link
            )
            link.click()
            if len(driver.window_handles) > 1:
                driver.switch_to.window(driver.window_handles[-1])
            return {
                "title": title,
                "rating": rating,
                "price": price,
                "url": driver.current_url
            }
        print(
            f"No product found with rating > {min_rating} and price < ₹{max_price}."
        )
        return None

if __name__ == "__main__":
    desired_size=input("Enter shirt size (S):").strip()
    browser = webdriver.Chrome()
    browser.maximize_window()
    try:
        selected = find_and_pick_blue_shirt(
            browser,
            search_query="blue shirt",
            size=desired_size,
            min_rating=4.5,
            max_price=1500,
            sort_high_rating_first=True,)
        print("Result:", selected)
        time.sleep(5)
    finally:
        browser.quit()