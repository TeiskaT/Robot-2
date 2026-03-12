from robocorp.tasks import task
from robocorp import browser

import RPA.HTTP
from RPA.Tables import Tables
from RPA.PDF import PDF
from RPA.Archive import Archive

library = Tables()
pdf = PDF()
archive = Archive()

@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    browser.configure(
        slowmo=10,
    )
    open_robot_order_website()
    download_csv_file()
    close_annoying_modal()
    loop_table()
    archive_receipts()


def open_robot_order_website():
    browser.goto("https://robotsparebinindustries.com/#/robot-order")

def download_csv_file():
    """Downloads excel file from the given URL"""
    http = RPA.HTTP.HTTP()
    http.download(url="https://robotsparebinindustries.com/orders.csv", overwrite=True)

def get_orders():
    # Luetaan tiedosto taulukoksi (Table-olento)
    # header=True kertoo robotille, että ensimmäinen rivi sisältää otsikot (Order number, Head, jne.)
    orders = library.read_table_from_csv("orders.csv", header=True)
    
    # Palautetaan taulukko, jotta voit käyttää sitä päätehtävässä
    return orders

def loop_table():
    orders = get_orders()
    for row in orders:
        fill_the_form(row)

    # Testivaiheessa: Klikataan esikatselua, jotta nähdään robotti
        page = browser.page()
        page.click("#preview")
        screenshot_path = screenshot_robot(row['Order number'])
        
        submit_order()

        # Tallennetaan kuitti ja yhdistetään kuva siihen
        pdf_path = store_receipt_as_pdf(row['Order number'])
        embed_robot_screenshot_to_receipt(screenshot_path, pdf_path)
        
        # Valmistellaan sivu seuraavaa tilausta varten
        click_order_another_robot()
        close_annoying_modal() # Modal pitää sulkea joka kerta uudestaan

def close_annoying_modal():
    page = browser.page()
    page.click("button:text('OK')")

def fill_the_form(row):
    page = browser.page()
    # 1. Valitse pää (Dropdown) - Käytetään saraketta 'Head'
    # Arvot ovat 1-6 merkkijonoina
    page.select_option("#head", row["Head"])
    
    # 2. Valitse vartalo (Radio button)
    # Valitaan ID:n perusteella, joka on muotoa "id-body-1", "id-body-2" jne.
    body_id = f"#id-body-{row['Body']}"
    page.click(body_id)
    
    # 3. Jalkojen lukumäärä (Se "ärsyttävä" kenttä)
    # Koska ID vaihtuu, käytetään CSS-valitsinta, joka etsii numerokentän placeholderilla
    page.fill("input[placeholder='Enter the part number for the legs']", row["Legs"])
    
    # 4. Toimitusosoite
    page.fill("#address", row["Address"])

def submit_order():
    page = browser.page()
    while True:
        page.click("#order")
        order_completion = page.query_selector("#order-completion")
        if(order_completion):
            break

def click_order_another_robot():
    page = browser.page()
    page.click("#order-another")

def store_receipt_as_pdf(order_number):
    page = browser.page()
    order_receipt_html = page.locator("#receipt").inner_html()
    # 2. Tallennetaan se PDF-tiedostoksi
    pdf_path = f"output/receipts/receipt_{order_number}.pdf"
    pdf.html_to_pdf(order_receipt_html, pdf_path)
    return pdf_path

def screenshot_robot(order_number):
    page = browser.page()
    # Otetaan kuva robotin esikatselusta
    screenshot_path = f"output/screenshots/robot_{order_number}.png"
    page.locator("#robot-preview-image").screenshot(path=screenshot_path)
    return screenshot_path

def embed_robot_screenshot_to_receipt(screenshot_path, pdf_path):
    # Lisätään kuva PDF-tiedostoon uutena sivuna (tai liitteenä)
    # Tässä tehtävässä kuva yleensä halutaan osaksi PDF:ää
    pdf.add_files_to_pdf(files=[screenshot_path], target_document=pdf_path, append=True)

def archive_receipts():
    # Pakataan koko kansio yhteen zip-tiedostoon
    # 'folder' on lähde ja 'archive_name' on lopputulos
    archive.archive_folder_with_zip(
        folder="output/receipts",
        archive_name="output/receipts.zip"
    )
