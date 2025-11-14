import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from openai import OpenAI

OPENAI_API_KEY = ""
LINKEDIN_COOKIE = ""

client = OpenAI(api_key=OPENAI_API_KEY)


def init_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    return driver


def safe_get(driver, selector):
    try:
        elem = driver.find_element(By.CSS_SELECTOR, selector)
        return elem.text.strip()
    except:
        return None


def safe_get_multi(driver, selectors):
    for selector in selectors:
        try:
            elem = driver.find_element(By.CSS_SELECTOR, selector)
            if elem and elem.text.strip():
                return elem.text.strip()
        except:
            pass
    return "Not available"


def scrape_linkedin_profile(url):
    driver = init_driver()

    driver.get("https://www.linkedin.com/")
    time.sleep(2)

    driver.add_cookie({
        "name": "li_at",
        "value": LINKEDIN_COOKIE,
        "domain": ".linkedin.com"
    })

    driver.get(url)
    time.sleep(3)

    name = safe_get_multi(driver, [
        "h1",
        ".text-heading-xlarge",
        "div.ph5 h1",
    ])

    title = safe_get_multi(driver, [
        ".text-body-medium.break-words",
        ".pv-text-details__left-panel .text-body-medium",
        ".pv-text-details__left-panel span",
    ])

    about = safe_get_multi(driver, [
        "div.inline-show-more-text--is-collapsed-with-line-clamp span[aria-hidden='true']",
        "div.inline-show-more-text span[aria-hidden='true']",
        "span[aria-hidden='true']"
    ])

    company = safe_get_multi(driver, [
        "div.inline-show-more-text--is-collapsed",
        "div.inline-show-more-text--is-collapsed span",
        "span.t-black--light.text-body-small",
        "span.hoverable-link-text.break-words.text-body-small.t-black",
        ".pv-text-details__right-panel span",
        ".t-14.t-black.t-normal"
    ])

    driver.quit()

    return {
        "name": name,
        "title": title,
        "company": company,
        "about": about
    }


def generate_email(profile):
    prompt = f"""
    Create a personalized professional email.

    Name: {profile['name']}
    Title: {profile['title']}
    Company: {profile['company']}
    About: {profile['about']}

    Requirements:
    - Include a strong subject line
    - Friendly introduction
    - Mention their background from LinkedIn
    - Short call-to-action
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7
    )

    content = response.choices[0].message.content

    subject = "No subject found"
    if "Subject:" in content:
        subject = content.split("Subject:")[1].split("\n")[0].strip()

    return {
        "subject": subject,
        "body": content.strip()
    }


def process_linkedin_profile(url):
    profile = scrape_linkedin_profile(url)
    email = generate_email(profile)

    return json.dumps({
        "profile": profile,
        "email": email
    }, indent=2)


if __name__ == "__main__":
    linkedin_url = input("\nEnter LinkedIn Profile URL: ").strip()
    print("\n⏳ Scraping LinkedIn Profile...\n")
    output = process_linkedin_profile(linkedin_url)
    print(output)
