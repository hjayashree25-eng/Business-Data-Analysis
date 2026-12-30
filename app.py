import streamlit as st
import mysql.connector
import pandas as pd

# Connect to MySQL
conn = mysql.connector.connect(
    host = "localhost",
    port = "3306",
    user = "root",
    password = "jayashree2521",
    database = "data_analysis")
if conn.is_connected():
    st.set_page_config(page_title="LogiTrack Dashboard", page_icon="🚚", layout="wide")
    st.title("🚚 LogiTrack: Delivery Performance Dashboard")
    st.markdown("***Track shipments, delays, drivers and customer feedback***")
    st.divider()
query = """
SELECT d.status, d.delay_hours, s.shipment_id, s.shipment_dt,
       w.name AS warehouse, r.route_type, dr.name AS driver,
       v.vehicle_type, f.rating, s.weight_kg, v.capacity_kg,
       r.distance_km, dr.experience, dr.rating AS driver_rating
FROM deliveries d
JOIN shipments s ON d.shipment_id = s.shipment_id
JOIN warehouses w ON s.warehouse_id = w.warehouse_id
JOIN routes r ON s.route_id = r.route_id
JOIN drivers dr ON s.driver_id = dr.driver_id
JOIN vehicles v ON s.vehicle_id = v.vehicle_id
LEFT JOIN feedback f ON d.delivery_id = f.delivery_id
"""
df = pd.read_sql(query, conn)
df["month"] = pd.to_datetime(df["shipment_dt"]).dt.strftime("%Y-%m")
## Sidebar filters
st.sidebar.header(" Dashboard Filters")

st.markdown("""
<style>
[data-testid="stMetric"] {
    background: white;
    border-radius: 14px;
    padding: 16px;
    border-left: 5px solid #0F766E;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
</style>
""", unsafe_allow_html=True)

month = st.sidebar.multiselect("Month", sorted(df["month"].unique()))
status = st.sidebar.multiselect("Delivery Status", sorted(df["status"].unique()))
warehouse = st.sidebar.multiselect("Warehouse", sorted(df["warehouse"].unique()))
route = st.sidebar.multiselect("Route Type", sorted(df["route_type"].unique()))
driver = st.sidebar.multiselect("Driver", sorted(df["driver"].unique()))
vehicle = st.sidebar.multiselect("Vehicle Type", sorted(df["vehicle_type"].unique()))
question = st.sidebar.selectbox(
    "Question",
    [
        "Question 1",
        "Question 2",
        "Question 3",
        "Question 4",
        "Question 5",
        "Question 6",
        "Question 7",
        "Question 8",
        "Question 9",
        "Question 10"
    ]
)
if month:
    df = df[df["month"].isin(month)]
if status:
    df = df[df["status"].isin(status)]
if warehouse:
    df = df[df["warehouse"].isin(warehouse)]
if route:
    df = df[df["route_type"].isin(route)]
if driver:
    df = df[df["driver"].isin(driver)]
if vehicle:
    df = df[df["vehicle_type"].isin(vehicle)]


## Business performance at a glance
completed_deliveries = df[df["status"].isin(["Delivered", "Delayed"])]

total_deliveries = len(completed_deliveries)
total_shipments = df["shipment_id"].nunique()
average_delay = round(completed_deliveries["delay_hours"].mean(), 2)
average_rating = round(completed_deliveries["rating"].mean(), 2)
success_rate = round(len(completed_deliveries) / max(len(df), 1) * 100, 1)
if completed_deliveries.empty:
    average_delay = "-"
    average_rating = "-"

st.markdown("***Business Overiew***")
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("📦 Total Deliveries", f"{total_deliveries:,}")
col2.metric("🚚 Total Shipments", f"{total_shipments:,}")
col3.metric("⏱️ Average Delay", f"{average_delay:.2f} hrs")
col4.metric("⭐ Average Rating", f"{average_rating:.2f}/5")
col5.metric("✅ Success Rate", f"{success_rate:.2f}%")

st.divider()
st.subheader("📊 Key Performance Indicators")
st.markdown("""
**KPI rules** (based on the selected filters)
- *Total Deliveries: records with status Delivered or Delayed*
- *Total Shipments: unique shipment IDs*
- *Avg Delay Hours: average delay of completed deliveries*
- *Avg Rating: average customer rating of completed deliveries*
- *Success Rate: completed deliveries ÷ all delivery records* × 100
""")

delivery ,driver_tab, vehicle_tab, feedback_tab, sql_tab = st.tabs(
    ["Delivery Analysis","Driver Performance",
     "Vehicle & Route","Customer Feedback","SqL Queries"]
)

with delivery:
    st.subheader("Delivery Status Distribution")
    st.bar_chart(df["status"].value_counts())
    st.subheader("Average Delay by Route Type")
    st.bar_chart(completed_deliveries.groupby("route_type")["delay_hours"].mean())

    st.subheader("Monthly Delivery Trends")
    st.line_chart(completed_deliveries["month"].value_counts().sort_index())

    st.subheader("Delay by Warehouse")
    st.bar_chart(completed_deliveries.groupby("warehouse")["delay_hours"].mean())

# 10 important questions in one tab

queries = {
    "1. Overall delivery performance": """SELECT status, COUNT(*) AS total,
ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM deliveries), 2) AS percentage
FROM deliveries GROUP BY status ORDER BY total DESC""",
    "2. Average delay by route type": """SELECT r.route_type, ROUND(AVG(d.delay_hours), 2) AS avg_delay
FROM deliveries d
JOIN shipments s ON d.shipment_id = s.shipment_id
JOIN routes r ON s.route_id = r.route_id
WHERE d.status IN ('Delivered', 'Delayed')
GROUP BY r.route_type ORDER BY avg_delay DESC""",
    "3. Top performing drivers": """WITH driver_stats AS (
    SELECT dr.driver_id, dr.name, dr.rating, COUNT(*) AS completed,
    ROUND(100 * AVG(d.delay_hours = 0), 2) AS on_time_rate
    FROM deliveries d
    JOIN shipments s ON d.shipment_id = s.shipment_id
    JOIN drivers dr ON s.driver_id = dr.driver_id
    WHERE d.status IN ('Delivered', 'Delayed')
    GROUP BY dr.driver_id, dr.name, dr.rating
    HAVING COUNT(*) >= 10)
SELECT *, RANK() OVER (ORDER BY on_time_rate DESC, rating DESC) AS driver_rank
FROM driver_stats ORDER BY driver_rank LIMIT 10""",
    "4. Delivery performance by warehouse": """SELECT w.name, w.city, COUNT(*) AS completed,
ROUND(AVG(d.delay_hours), 2) AS avg_delay
FROM deliveries d
JOIN shipments s ON d.shipment_id = s.shipment_id
JOIN warehouses w ON s.warehouse_id = w.warehouse_id
WHERE d.status IN ('Delivered', 'Delayed')
GROUP BY w.warehouse_id, w.name, w.city ORDER BY avg_delay DESC""",
    "5. Monthly delivery trends": """SELECT DATE_FORMAT(actual_dt, '%Y-%m') AS month, COUNT(*) AS completed,
SUM(delay_hours > 0) AS delayed_count
FROM deliveries WHERE status IN ('Delivered', 'Delayed')
GROUP BY month ORDER BY month""",
    "6. Vehicle utilization": """SELECT v.vehicle_type, COUNT(*) AS trips,
ROUND(100 * AVG(s.weight_kg / v.capacity_kg), 2) AS avg_load_percent
FROM shipments s JOIN vehicles v ON s.vehicle_id = v.vehicle_id
GROUP BY v.vehicle_type ORDER BY avg_load_percent DESC""",
    "7. Rating by delivery status": """SELECT d.status, ROUND(AVG(f.rating), 2) AS avg_rating, COUNT(*) AS reviews
FROM feedback f JOIN deliveries d ON f.delivery_id = d.delivery_id
WHERE d.status IN ('Delivered', 'Delayed')
GROUP BY d.status""",
    "8. Delay by distance category": """SELECT r.distance_category, COUNT(*) AS completed,
ROUND(AVG(d.delay_hours), 2) AS avg_delay
FROM deliveries d
JOIN shipments s ON d.shipment_id = s.shipment_id
JOIN routes r ON s.route_id = r.route_id
WHERE d.status IN ('Delivered', 'Delayed')
GROUP BY r.distance_category ORDER BY avg_delay DESC""",
    "9. Driver performance by experience level": """SELECT dr.experience_level, COUNT(*) AS completed,
ROUND(AVG(d.delay_hours), 2) AS avg_delay,
ROUND(AVG(dr.rating), 2) AS avg_driver_rating
FROM deliveries d
JOIN shipments s ON d.shipment_id = s.shipment_id
JOIN drivers dr ON s.driver_id = dr.driver_id
WHERE d.status IN ('Delivered', 'Delayed')
GROUP BY dr.experience_level ORDER BY avg_delay""",
    "10. Day of week analysis": """SELECT DAYNAME(actual_dt) AS day_name, COUNT(*) AS completed,
ROUND(AVG(delay_hours), 2) AS avg_delay
FROM deliveries WHERE status IN ('Delivered', 'Delayed')
GROUP BY day_name ORDER BY avg_delay DESC""",
}
    ## Driver performance
with driver_tab:
    st.subheader("Top 10 Drivers by Rating")
    drivers = completed_deliveries[["driver", "driver_rating"]].drop_duplicates()
    st.dataframe(drivers.nlargest(10, "driver_rating"))

    st.subheader("Experience vs Average Delay")
    st.bar_chart(completed_deliveries.groupby("experience")["delay_hours"].mean())

    st.subheader("Driver Workload")
    st.bar_chart(completed_deliveries["driver"].value_counts())

## Vehicle & Route Analysis
with vehicle_tab:
    st.subheader("Vehicle Utilization (average load %)")
    load = completed_deliveries["weight_kg"] / completed_deliveries["capacity_kg"] * 100
    st.bar_chart(load.groupby(completed_deliveries["vehicle_type"]).mean())

    st.subheader("Route Performance Comparison")
    route_table = completed_deliveries.groupby("route_type")[["delay_hours", "rating"]].mean()
    st.dataframe(route_table)
    st.subheader("Distance vs Delay")
    st.scatter_chart(completed_deliveries, x="distance_km", y="delay_hours")

## Customer Feedback
with feedback_tab:
    st.subheader("Rating Distribution")
    st.bar_chart(completed_deliveries["rating"].value_counts().sort_index())

    st.subheader("Rating by Delivery Status")
    st.bar_chart(completed_deliveries.groupby("status")["rating"].mean())

    st.subheader("Rating Trend Over Time")
    st.line_chart(completed_deliveries.groupby("month")["rating"].mean())

with sql_tab:
    st.header("10 Important Questions")
    n = int(question.split()[1])
    st.subheader(list(queries.keys())[n - 1])
    done = completed_deliveries

    if n == 1:
        answer = df["status"].value_counts().to_frame("total")
        answer["percentage"] = 100 * answer["total"] / len(df)
    elif n == 2:
        answer = done.groupby("route_type").agg(
            avg_delay=("delay_hours", "mean")).sort_values("avg_delay", ascending=False)
    elif n == 3:
        answer = done.assign(on_time=done["delay_hours"].eq(0) * 100).groupby("driver").agg(
            rating=("driver_rating", "first"),
            completed=("on_time", "size"),
            on_time_rate=("on_time", "mean"))
        answer = answer[answer["completed"] >= 10].sort_values(
            ["on_time_rate", "rating"], ascending=False).head(10)
    elif n == 4:
        answer = done.groupby("warehouse").agg(
            completed=("delay_hours", "size"),
            avg_delay=("delay_hours", "mean")).sort_values("avg_delay", ascending=False)
    elif n == 5:
        answer = done.assign(late=done["delay_hours"] > 0).groupby("month").agg(
            completed=("late", "size"),
            delayed_count=("late", "sum"))
    elif n == 6:
        load = 100 * df["weight_kg"] / df["capacity_kg"]
        answer = df.assign(load=load).groupby("vehicle_type").agg(
            trips=("load", "size"),
            avg_load_percent=("load", "mean")).sort_values("avg_load_percent", ascending=False)
    elif n == 7:
        answer = done.groupby("status").agg(
            avg_rating=("rating", "mean"),
            feedback_count=("rating", "count"))
    elif n == 8:
        category = pd.cut(done["distance_km"],
                          bins=[0, 300, 800, float("inf")],
                          labels=["Short", "Medium", "Long"]).rename("distance_category")
        answer = done.groupby(category, observed=True).agg(
            completed=("delay_hours", "size"),
            avg_delay=("delay_hours", "mean")).sort_values("avg_delay", ascending=False)
    elif n == 9:
        answer = done.groupby("experience").agg(
            completed=("delay_hours", "size"),
            avg_delay=("delay_hours", "mean"),
            avg_driver_rating=("driver_rating", "mean")).sort_values("avg_delay")
    else:
        st.write(df.columns.tolist())

    st.dataframe(answer.round(2))