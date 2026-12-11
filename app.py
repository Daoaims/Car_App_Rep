import streamlit as st
from scraper import scrape
from cleaning import clean
from database import init_db, read_table, save

# >>> A REMPLACER par les liens de vos deux formulaires <<<
KOBO_URL = "https://ee.kobotoolbox.org/x/W0divRRN"
GOOGLE_URL = "https://docs.google.com/forms/d/e/1FAIpQLSdhweKAoo5EPv3E6BzlDXpgbg3N5mbD6mo6rjDw6C2BxekaGQ/viewform?usp=header"

SOURCES = {"Dakar-Auto": "dakar_auto", "Gaaraas": "gaaraas"}

st.set_page_config(page_title="Senegal Car Data", page_icon="🚗", layout="wide")
init_db()
st.title("🚗 Senegal Car Data")
menu = st.sidebar.radio("Menu", ["Scrape data", "Download raw data", "Dashboard", "Evaluate the app"])

if menu == "Scrape data":
    name = st.selectbox("Source", SOURCES)
    first = st.number_input("First page", 1, 3000, 1)
    count = st.number_input("Number of pages", 1, 100, 2)
    if st.button("Start scraping"):
        bar = st.progress(0.0)
        try:
            df = clean(scrape(SOURCES[name], int(first), int(first + count - 1), bar.progress))
        except Exception as error:
            st.error(f"Scraping failed: {error}")
        else:
            if df.empty:
                st.warning("No data found (site unavailable, blocked or changed).")
            else:
                save(df, SOURCES[name])
                st.success(f"{len(df)} listings scraped and saved to the database.")
                st.dataframe(df)
                st.download_button("Download CSV", df.to_csv(index=False), f"{SOURCES[name]}_scraped.csv")

elif menu == "Download raw data":
    st.write("Raw (uncleaned) data collected with the Web Scraper Chrome extension.")
    for name, key in SOURCES.items():
        with open(f"data/{key}_raw.csv", "rb") as f:
            st.download_button(f"Download {name} raw data", f.read(), f"{key}_raw.csv", "text/csv")

elif menu == "Dashboard":
    name = st.selectbox("Source", SOURCES)
    df = read_table(SOURCES[name])
    if df.empty:
        st.info("No cleaned data yet for this source.")
        st.stop()
    brands = st.multiselect("Brands", sorted(df["brand"].dropna().unique()))
    if brands:
        df = df[df["brand"].isin(brands)]
    a, b, c = st.columns(3)
    a.metric("Listings", f"{len(df):,}")
    b.metric("Median price (F CFA)", f"{df['price'].median():,.0f}")
    c.metric("Median mileage (km)", f"{df['mileage'].median():,.0f}")
    left, right = st.columns(2)
    left.subheader("Top 10 brands")
    left.bar_chart(df["brand"].value_counts().head(10))
    right.subheader("Median price by year")
    right.line_chart(df.groupby("year")["price"].median())
    gearbox = "transmission" if "transmission" in df else "gearbox_type"
    extra = "fuel_type" if "fuel_type" in df else "region_sale"
    left.subheader("Gearbox")
    left.bar_chart(df[gearbox].value_counts())
    right.subheader(extra.replace("_", " ").title())
    right.bar_chart(df[extra].value_counts().head(10))
    st.dataframe(df)

else:
    st.write("Please give us your feedback using one of these forms.")
    st.link_button("Kobo form", KOBO_URL)
    st.link_button("Google form", GOOGLE_URL)
