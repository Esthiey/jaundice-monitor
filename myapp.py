import streamlit as st
import sqlite3
import datetime
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
from datetime import datetime
import hashlib

# Page configuration
st.set_page_config(
    page_title="Neonatal Jaundice Monitor",
    page_icon="👶",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for beautiful styling
st.markdown("""
<style>
    /* Main container styling */
    .main {
        padding: 0rem 1rem;
    }
    
    /* Gradient background for headers */
    .gradient-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    /* Card styling */
    .custom-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        margin-bottom: 1rem;
        border-left: 4px solid #667eea;
    }
    
    /* Metric cards */
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    /* Risk badges */
    .risk-low {
        background: linear-gradient(135deg, #84fab0 0%, #8fd3f4 100%);
        padding: 0.5rem 1rem;
        border-radius: 25px;
        color: white;
        font-weight: bold;
        text-align: center;
    }
    
    .risk-medium {
        background: linear-gradient(135deg, #fad961 0%, #f76b1c 100%);
        padding: 0.5rem 1rem;
        border-radius: 25px;
        color: white;
        font-weight: bold;
        text-align: center;
    }
    
    .risk-high {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        padding: 0.5rem 1rem;
        border-radius: 25px;
        color: white;
        font-weight: bold;
        text-align: center;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.5rem 2rem;
        border-radius: 25px;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
    }
    
    /* Info boxes */
    .info-box {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

DATABASE = "hospital_records.db"

# ---------------- DATABASE ---------------- #

def create_database():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS babies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        baby_id TEXT,
        age REAL,
        weight REAL,
        gestation REAL,
        bilirubin REAL,
        risk TEXT,
        timestamp TEXT
    )
    """)

    conn.commit()
    conn.close()

# ---------------- LOGIC ---------------- #

def bhutani_zone(age, bilirubin):
    if age < 24:
        if bilirubin < 5:
            return "Zone 1 (Low Risk)", "#84fab0"
        elif bilirubin < 8:
            return "Zone 2 (Low-Intermediate)", "#8fd3f4"
        elif bilirubin < 12:
            return "Zone 3 (High-Intermediate)", "#fad961"
        else:
            return "Zone 4 (High Risk)", "#f5576c"

    elif age < 48:
        if bilirubin < 8:
            return "Zone 1 (Low Risk)", "#84fab0"
        elif bilirubin < 12:
            return "Zone 2 (Low-Intermediate)", "#8fd3f4"
        elif bilirubin < 15:
            return "Zone 3 (High-Intermediate)", "#fad961"
        else:
            return "Zone 4 (High Risk)", "#f5576c"

    else:
        if bilirubin < 10:
            return "Zone 1 (Low Risk)", "#84fab0"
        elif bilirubin < 15:
            return "Zone 2 (Low-Intermediate)", "#8fd3f4"
        elif bilirubin < 18:
            return "Zone 3 (High-Intermediate)", "#fad961"
        else:
            return "Zone 4 (High Risk)", "#f5576c"

def assess_risk(age, gestation, bilirubin):
    premature = gestation < 37

    if age < 24:
        low, medium = 5, 8
    elif age < 48:
        low, medium = 8, 12
    else:
        low, medium = 10, 15

    if premature:
        low -= 1
        medium -= 2

    if bilirubin < low:
        return "LOW RISK", "#84fab0"
    elif bilirubin < medium:
        return "MEDIUM RISK", "#fad961"
    else:
        return "HIGH RISK", "#f5576c"

# ---------------- DATABASE ACTIONS ---------------- #

def save_record(baby_id, age, weight, gestation, bilirubin, risk):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO babies
    (baby_id, age, weight, gestation, bilirubin, risk, timestamp)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        baby_id, age, weight, gestation, bilirubin, risk,
        str(datetime.now())
    ))

    conn.commit()
    conn.close()

def get_records():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM babies")
    rows = cursor.fetchall()

    conn.close()
    return rows

def get_baby_data(baby_id):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT age, bilirubin, timestamp FROM babies WHERE baby_id=? ORDER BY age",
        (baby_id,)
    )

    data = cursor.fetchall()
    conn.close()
    return data

def get_dashboard_stats():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM babies")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM babies WHERE risk='LOW RISK'")
    low = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM babies WHERE risk='MEDIUM RISK'")
    med = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM babies WHERE risk='HIGH RISK'")
    high = cursor.fetchone()[0]
    
    cursor.execute("SELECT AVG(weight) FROM babies")
    avg_weight = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT AVG(gestation) FROM babies")
    avg_gestation = cursor.fetchone()[0] or 0

    conn.close()
    return total, low, med, high, avg_weight, avg_gestation

# ---------------- UI ---------------- #

# Header
st.markdown("""
<div class="gradient-header">
    <h1 style="margin:0;">👶 Neonatal Jaundice Monitoring System</h1>
    <p style="margin:0; opacity:0.9;">Advanced monitoring and prediction for neonatal care</p>
</div>
""", unsafe_allow_html=True)

create_database()

# Sidebar with improved styling
with st.sidebar:
    st.markdown("## 🌈 Navigation")
    menu = st.selectbox("", [
        "🏠 Dashboard",
        "👶 Monitor Baby",
        "📊 View Records",
        "📈 Trend Graph",
        "🔮 Predict Bilirubin",
        "📋 Reports"
    ])
    
    st.markdown("---")
    st.markdown("### 📌 Quick Tips")
    st.info("⚠️ High risk babies need immediate phototherapy")
    
    # Remove the emoji from menu selection for logic
    menu_option = menu.split(" ")[1] if len(menu.split(" ")) > 1 else menu[2:]

# ---------------- DASHBOARD ---------------- #

if menu.startswith("🏠"):
    st.markdown("## 📊 Clinical Dashboard")
    
    total, low, med, high, avg_weight, avg_gestation = get_dashboard_stats()
    
    # Metrics in columns
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div class="metric-card">
            <h3 style="margin:0;">Total Records</h3>
            <h1 style="margin:0; font-size:3rem;">{}</h1>
        </div>
        """.format(total), unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #84fab0 0%, #8fd3f4 100%); padding:1.5rem; border-radius:15px; color:white; text-align:center;">
            <h3 style="margin:0;">Low Risk</h3>
            <h1 style="margin:0; font-size:3rem;">{}</h1>
        </div>
        """.format(low), unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #fad961 0%, #f76b1c 100%); padding:1.5rem; border-radius:15px; color:white; text-align:center;">
            <h3 style="margin:0;">Medium Risk</h3>
            <h1 style="margin:0; font-size:3rem;">{}</h1>
        </div>
        """.format(med), unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); padding:1.5rem; border-radius:15px; color:white; text-align:center;">
            <h3 style="margin:0;">High Risk</h3>
            <h1 style="margin:0; font-size:3rem;">{}</h1>
        </div>
        """.format(high), unsafe_allow_html=True)
    
    # Second row of metrics
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div class="custom-card">
            <h3>📊 Average Statistics</h3>
            <p>Average Weight: <strong>{:.2f} kg</strong></p>
            <p>Average Gestation: <strong>{:.1f} weeks</strong></p>
        </div>
        """.format(avg_weight, avg_gestation), unsafe_allow_html=True)
    
    with col2:
        # Risk distribution pie chart
        if total > 0:
            fig = go.Figure(data=[go.Pie(
                labels=['Low Risk', 'Medium Risk', 'High Risk'],
                values=[low, med, high],
                marker_colors=['#84fab0', '#fad961', '#f5576c'],
                hole=.3
            )])
            fig.update_layout(
                title="Risk Distribution",
                showlegend=True,
                height=300,
                margin=dict(l=20, r=20, t=40, b=20)
            )
            st.plotly_chart(fig, use_container_width=True)

# ---------------- MONITOR BABY ---------------- #

elif menu.startswith("👶"):
    st.markdown("## 👶 New Baby Assessment")
    
    with st.container():
        st.markdown('<div class="custom-card">', unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            baby_id = st.text_input("🆔 Baby ID", placeholder="Enter unique ID")
            age = st.number_input("⏰ Age (hours)", min_value=0.0, step=0.5)
            weight = st.number_input("⚖️ Weight (kg)", min_value=0.0, step=0.1)
        
        with col2:
            gestation = st.number_input("📅 Gestation (weeks)", min_value=0.0, max_value=42.0, step=0.5)
            bilirubin = st.number_input("🧪 Bilirubin Level", min_value=0.0, step=0.1)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        if st.button("🔍 Assess & Save", use_container_width=True):
            if baby_id and age > 0 and bilirubin > 0:
                risk, risk_color = assess_risk(age, gestation, bilirubin)
                zone, zone_color = bhutani_zone(age, bilirubin)
                
                # Display results with beautiful styling
                st.markdown("### 📋 Assessment Results")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown(f"""
                    <div style="background: {risk_color}; padding:1rem; border-radius:10px; color:white; text-align:center;">
                        <h3 style="margin:0;">{risk}</h3>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col2:
                    st.markdown(f"""
                    <div style="background: {zone_color}; padding:1rem; border-radius:10px; color:white; text-align:center;">
                        <h3 style="margin:0;">{zone}</h3>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Save record
                save_record(baby_id, age, weight, gestation, bilirubin, risk)
                st.success("✅ Record saved successfully!")
                
                # Recommendations
                st.markdown("### 💡 Recommendations")
                if risk == "LOW RISK":
                    st.info("Continue routine monitoring. Check again in 12-24 hours.")
                elif risk == "MEDIUM RISK":
                    st.warning("Monitor closely. Consider repeat bilirubin in 6-12 hours.")
                else:
                    st.error("URGENT: Initiate phototherapy immediately and consult neonatologist!")
            else:
                st.error("Please fill in all required fields")

# ---------------- VIEW RECORDS ---------------- #

elif menu.startswith("📊"):
    st.markdown("## 📋 Patient Records")
    
    records = get_records()
    
    if records:
        # Convert to DataFrame for better display
        df = pd.DataFrame(records, columns=['ID', 'Baby ID', 'Age', 'Weight', 'Gestation', 
                                           'Bilirubin', 'Risk', 'Timestamp'])
        
        # Color code the risk column
        def color_risk(val):
            if val == 'LOW RISK':
                return 'background-color: #84fab0'
            elif val == 'MEDIUM RISK':
                return 'background-color: #fad961'
            else:
                return 'background-color: #f5576c; color: white'
        
        styled_df = df.style.applymap(color_risk, subset=['Risk'])
        st.dataframe(styled_df, use_container_width=True)
        
        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download as CSV",
            data=csv,
            file_name=f"jaundice_records_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
        )
    else:
        st.info("📭 No records found. Start by monitoring a baby!")

# ---------------- GRAPH ---------------- #

elif menu.startswith("📈"):
    st.markdown("## 📈 Bilirubin Trend Analysis")
    
    baby_id = st.text_input("🔍 Enter Baby ID to analyze")
    
    if st.button("📊 Generate Graph", use_container_width=True):
        data = get_baby_data(baby_id)
        
        if len(data) == 0:
            st.warning("⚠️ No data found for this baby ID")
        else:
            ages = [d[0] for d in data]
            bilirubin = [d[1] for d in data]
            timestamps = [d[2] for d in data]
            
            # Create interactive plotly graph
            fig = go.Figure()
            
            # Add trace
            fig.add_trace(go.Scatter(
                x=ages,
                y=bilirubin,
                mode='lines+markers',
                name='Bilirubin Level',
                line=dict(color='#667eea', width=3),
                marker=dict(size=10, color='#764ba2'),
                text=timestamps,
                hovertemplate='<b>Age:</b> %{x} hours<br>' +
                            '<b>Bilirubin:</b> %{y} mg/dL<br>' +
                            '<b>Time:</b> %{text}<extra></extra>'
            ))
            
            # Add risk zone shading
            fig.add_hrect(y0=0, y1=8, line_width=0, fillcolor="#84fab0", opacity=0.2)
            fig.add_hrect(y0=8, y1=12, line_width=0, fillcolor="#fad961", opacity=0.2)
            fig.add_hrect(y0=12, y1=25, line_width=0, fillcolor="#f5576c", opacity=0.2)
            
            fig.update_layout(
                title=f"Bilirubin Trend for Baby {baby_id}",
                xaxis_title="Age (hours)",
                yaxis_title="Bilirubin Level (mg/dL)",
                hovermode='x unified',
                height=500,
                showlegend=False
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Statistics
            st.markdown("### 📊 Trend Statistics")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Average", f"{np.mean(bilirubin):.2f} mg/dL")
            with col2:
                st.metric("Minimum", f"{min(bilirubin):.2f} mg/dL")
            with col3:
                st.metric("Maximum", f"{max(bilirubin):.2f} mg/dL")

# ---------------- PREDICTION ---------------- #

elif menu.startswith("🔮"):
    st.markdown("## 🔮 AI-Powered Prediction")
    st.markdown('<div class="info-box">🤖 Using machine learning to predict bilirubin levels in the next 6 hours</div>', 
                unsafe_allow_html=True)
    
    baby_id = st.text_input("🔍 Enter Baby ID for prediction")
    
    if st.button("🎯 Generate Prediction", use_container_width=True):
        data = get_baby_data(baby_id)
        
        if len(data) < 2:
            st.warning("⚠️ Need at least 2 data points for prediction")
        else:
            ages = np.array([d[0] for d in data]).reshape(-1, 1)
            bilirubin = np.array([d[1] for d in data])
            
            model = LinearRegression()
            model.fit(ages, bilirubin)
            
            # Make prediction
            future_age = max(ages)[0] + 6
            prediction = model.predict([[future_age]])
            
            # Display prediction with styling
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("""
                <div class="metric-card">
                    <h3 style="margin:0;">Current Level</h3>
                    <h1 style="margin:0; font-size:2.5rem;">{:.2f} mg/dL</h1>
                </div>
                """.format(bilirubin[-1]), unsafe_allow_html=True)
            
            with col2:
                st.markdown("""
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding:1.5rem; border-radius:15px; color:white; text-align:center;">
                    <h3 style="margin:0;">Predicted (6h)</h3>
                    <h1 style="margin:0; font-size:2.5rem;">{:.2f} mg/dL</h1>
                </div>
                """.format(prediction[0]), unsafe_allow_html=True)
            
            # Prediction visualization
            fig = go.Figure()
            
            # Historical data
            fig.add_trace(go.Scatter(
                x=ages.flatten(),
                y=bilirubin,
                mode='markers+lines',
                name='Historical',
                line=dict(color='#84fab0', width=2),
                marker=dict(size=8)
            ))
            
            # Prediction
            fig.add_trace(go.Scatter(
                x=[ages[-1][0], future_age],
                y=[bilirubin[-1], prediction[0]],
                mode='lines+markers',
                name='Prediction',
                line=dict(color='#f5576c', width=3, dash='dash'),
                marker=dict(size=10, symbol='star')
            ))
            
            fig.update_layout(
                title="Bilirubin Prediction Trend",
                xaxis_title="Age (hours)",
                yaxis_title="Bilirubin Level (mg/dL)",
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)

# ---------------- REPORTS ---------------- #

elif menu.startswith("📋"):
    st.markdown("## 📋 Clinical Reports")
    
    records = get_records()
    
    if records:
        df = pd.DataFrame(records, columns=['ID', 'Baby ID', 'Age', 'Weight', 'Gestation', 
                                           'Bilirubin', 'Risk', 'Timestamp'])
        
        # Summary statistics
        st.markdown("### 📊 Summary Statistics")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Babies", df['Baby ID'].nunique())
        with col2:
            st.metric("Average Bilirubin", f"{df['Bilirubin'].mean():.2f} mg/dL")
        with col3:
            st.metric("Premature Babies", len(df[df['Gestation'] < 37]))
        
        # Risk distribution over time
        st.markdown("### 📈 Risk Distribution Over Time")
        
        df['Date'] = pd.to_datetime(df['Timestamp']).dt.date
        risk_over_time = df.groupby(['Date', 'Risk']).size().reset_index(name='Count')
        
        fig = px.bar(risk_over_time, x='Date', y='Count', color='Risk',
                     color_discrete_map={'LOW RISK': '#84fab0', 
                                       'MEDIUM RISK': '#fad961', 
                                       'HIGH RISK': '#f5576c'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        
    else:
        st.info("No data available for reports")

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; padding: 1rem;">
    <p>👶 Neonatal Jaundice Monitoring System | Version 2.0 | Made with ❤️ for neonatal care</p>
</div>
""", unsafe_allow_html=True)