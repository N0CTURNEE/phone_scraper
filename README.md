# 📍 Phone Scraper

### Intelligent Business Contact Extraction with Python & Playwright

A browser automation application designed to collect publicly available business contact information from **Google Maps** and **Bama Automotive** through a local web interface.

Built with Python and Playwright, Phone Scraper combines location-based searches, browser automation, contact extraction, and structured data export in one application.

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Playwright-Browser%20Automation-2EAD33?style=for-the-badge&logo=playwright&logoColor=white" alt="Playwright">
  <img src="https://img.shields.io/badge/Interface-Local%20Web%20App-6C63FF?style=for-the-badge" alt="Local Web App">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Python-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Platform">
</p>

---

## 🚀 Overview

Phone Scraper provides two dedicated scraping modules:

- **Google Maps:** Search for businesses by category and city, then collect available contact details and location information.
- **Bama Automotive:** Explore vehicle listings and extract available seller contact information, with support for personal and dealership listings.

Both modules are accessible through a browser-based dashboard running locally on your machine.

The application also supports structured exports, progress monitoring, and duplicate removal.

---

## ✨ Core Features

### 🗺️ Google Maps Extraction

- Search for businesses using categories and city names.
- Location-based search using map coordinates.
- Extract available business phone numbers.
- Collect business addresses and related information.
- Normalize phone numbers, including Persian and Arabic digits.
- Clean extracted addresses and remove Google Plus Codes.
- Deduplicate collected records.

### 🚗 Bama Automotive Extraction

- Collect contact information from vehicle listings.
- Filter listings by province and city.
- Choose between personal and dealership listings.
- Extract available seller phone numbers.
- Retrieve dealership-related address information when available.
- Support browser session handling and login workflows.
- Monitor the scraping process through progress updates.

### 📊 Data Export & Management

Collected records can be exported into three formats:

| Format | Description |
|:---|:---|
| CSV | Convenient for spreadsheets and data analysis |
| JSON | Structured data for applications and automation |
| TXT | Simple text-based output |

Additional capabilities:

- Automatic result saving.
- Duplicate record removal.
- Organized output filenames.
- Access to generated files through the local interface.

### 🖥️ Local Web Dashboard

- Browser-based graphical interface.
- Dedicated Google Maps and Bama sections.
- Location and search configuration.
- Personal and dealership listing selection.
- Live scraping progress updates.
- Generated output file access.

---

## 🧰 Technology Stack

| Technology | Role |
|:---|:---|
| Python | Application logic and data processing |
| Playwright | Browser automation |
| Chromium | Automated browser engine |
| HTML | Web interface structure |
| CSS | Interface styling |
| JavaScript | Client-side interactions |
| JSON | Structured data handling |
| CSV / TXT | Export formats |

---

## 📂 Project Architecture

```text
phone_scraper/
│
├── main.py
│   └── Local web server, dashboard and application entry point
│
├── fetch_bama_slugs.py
│   └── Province and city slug extraction utility
│
├── requirements.txt
│   └── Python dependencies
│
├── README.md
│
├── scrapers/
│   ├── __init__.py
│   ├── googlemaps.py
│   │   └── Google Maps extraction module
│   │
│   └── bama.py
│       └── Bama Automotive extraction module
│
└── output/
    └── Generated CSV, JSON and TXT files
```

---

## ⚙️ Installation

### Prerequisites

Make sure you have the following installed:

- Python 3
- pip
- Google Chrome or a compatible Chromium installation

### 1. Clone the Repository

```bash
git clone https://github.com/N0CTURNEE/phone_scraper.git
```

### 2. Navigate to the Project

```bash
cd phone_scraper
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright Chromium

```bash
playwright install chromium
```

---

## ▶️ Running the Application

Start the local application:

```bash
python main.py
```

By default, the dashboard runs at:

```text
http://127.0.0.1:5050
```

Open this address in your browser to access the application.

### Custom Port

To run the application on another port:

```bash
python main.py --port 8080
```

Then visit:

```text
http://127.0.0.1:8080
```

---

## 📖 How to Use

### Google Maps

1. Open the local dashboard.
2. Select the Google Maps section.
3. Enter the business category.
4. Select the target city.
5. Configure the desired number of results.
6. Start the extraction process.
7. Monitor progress and access the generated files.

### Bama Automotive

1. Open the Bama section.
2. Enter the required mobile number for the login workflow.
3. Select a province and city.
4. Choose the listing type:
   - Personal listings
   - Dealership listings
5. Set the desired number of listings.
6. Start the extraction process.
7. Monitor progress and access the generated results.

---

## 📦 Output Directory

All generated files are stored in the `output/` directory.

Example:

```text
output/
│
├── business_category_city_timestamp.csv
├── business_category_city_timestamp.json
└── business_category_city_timestamp.txt
```

The output directory is excluded from Git tracking to prevent generated data from being uploaded accidentally.

---

## 🔐 Privacy & Responsible Use

Phone numbers and business contact details can include personal information. Use this application responsibly.

- Collect and process contact information only when you have an appropriate legal basis.
- Do not use personal phone numbers for unsolicited advertising, bulk messaging, or distribution without appropriate consent.
- Respect the terms of service and applicable policies of Google Maps and Bama Automotive.
- Protect browser profiles, authentication cookies, and session data.
- The Bama module may temporarily copy Chrome session files into a temporary system directory during browser startup.
- Do not share authentication data or generated datasets containing personal information.

**The user is responsible for ensuring that all data collection and subsequent use comply with applicable laws and platform policies.**

---

## ⚠️ Limitations

- Extraction depends on the availability of publicly accessible information.
- Website interface or API changes may affect scraping functionality.
- Authentication requirements may change over time.
- Results may vary depending on search queries, location, and website restrictions.
- An active internet connection is required for scraping.

---

## 📄 License

This project is distributed under the license included in the repository.

See [LICENSE](LICENSE) for details.

---

<p align="center">
  <strong>Phone Scraper</strong>
  <br>
  Python-powered contact extraction from Google Maps and Bama Automotive.
</p>
