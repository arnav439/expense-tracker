import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Smart Expense Tracker", layout="wide", page_icon="💰")

# ====================== DATABASE SETUP ======================
def init_db():
    conn = sqlite3.connect('expense.db')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            trans_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            description TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# ====================== CACHED FUNCTIONS ======================
@st.cache_data(ttl=300)   # Cache for 5 minutes
def get_user_transactions(user_id):
    """Fetch transactions - This will be cached"""
    conn = sqlite3.connect('expense.db')
    df = pd.read_sql("""
        SELECT * FROM transactions 
        WHERE user_id = ? 
        ORDER BY date DESC
    """, conn, params=(user_id,))
    conn.close()
    return df


@st.cache_data(ttl=300)
def get_summary_data(user_id):
    """Get Income, Expense, Balance"""
    df = get_user_transactions(user_id)
    if df.empty:
        return 0.0, 0.0, 0.0
    income = df[df['type'] == 'income']['amount'].sum()
    expense = df[df['type'] == 'expense']['amount'].sum()
    return income, expense, income - expense


# ====================== SESSION STATE ======================
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.name = None
    st.session_state.edit_id = None

st.title("💰 Smart Expense Tracker")
st.subheader("BCA 5th Semester Minor Project")

# ====================== LOGIN / REGISTER ======================
if not st.session_state.logged_in:
    tab1, tab2 = st.tabs(["🔑 Login", "📝 Register"])
    
    with tab1:
        email = st.text_input("Email Address", key="login_email")
        password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login", type="primary"):
            conn = sqlite3.connect('expense.db')
            user = conn.execute("SELECT * FROM users WHERE email=? AND password=?", 
                              (email, password)).fetchone()
            conn.close()
            if user:
                st.session_state.logged_in = True
                st.session_state.user_id = user[0]
                st.session_state.name = user[1]
                st.success(f"Welcome back, {user[1]}! 🎉")
                st.rerun()
            else:
                st.error("Invalid credentials")

    with tab2:
        name = st.text_input("Full Name")
        email = st.text_input("Email Address", key="reg_email")
        password = st.text_input("Password", type="password", key="reg_pass")
        if st.button("Register", type="primary"):
            try:
                conn = sqlite3.connect('expense.db')
                conn.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                           (name, email, password))
                conn.commit()
                conn.close()
                st.success("Registration Successful! Please Login.")
            except:
                st.error("Email already exists!")

# ====================== MAIN APPLICATION ======================
else:
    st.sidebar.success(f"👤 {st.session_state.name}")
    
    # Refresh Cache Button
    if st.sidebar.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.success("Cache Cleared & Data Refreshed!")
        st.rerun()
    
    page = st.sidebar.radio("Navigation", 
        ["🏠 Dashboard", "➕ Add Transaction", "📋 All Transactions", "📊 Reports & Analytics", "🚪 Logout"])

    # ------------------- DASHBOARD -------------------
    if page == "🏠 Dashboard":
        st.title("Finance Overview")
        
        income, expense, balance = get_summary_data(st.session_state.user_id)
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Income", f"₹ {income:,.2f}")
        col2.metric("Total Expense", f"₹ {expense:,.2f}")
        col3.metric("Current Balance", f"₹ {balance:,.2f}")
        
        st.subheader("Recent Transactions")
        df = get_user_transactions(st.session_state.user_id)
        if not df.empty:
            st.dataframe(df.head(5)[['date', 'type', 'amount', 'category', 'description']], 
                        use_container_width=True)
        else:
            st.info("No transactions yet.")

    # ------------------- ADD TRANSACTION -------------------
    elif page == "➕ Add Transaction":
        st.title("➕ Add New Transaction")
        trans_type = st.radio("Type", ["Expense", "Income"], horizontal=True)
        
        col1, col2 = st.columns(2)
        with col1:
            amount = st.number_input("Amount ₹", min_value=1.0)
            category = st.selectbox("Category", 
                ["Food","Transport","Rent","Shopping","Bills","Entertainment",
                 "Healthcare","Salary","Freelance","Investment","Others"])
        with col2:
            date = st.date_input("Date", datetime.today())
            description = st.text_input("Description")
        
        if st.button("Save Transaction", type="primary"):
            conn = sqlite3.connect('expense.db')
            conn.execute('''INSERT INTO transactions 
                (user_id, type, amount, category, date, description)
                VALUES (?, ?, ?, ?, ?, ?)''',
                (st.session_state.user_id, trans_type.lower(), amount, category, str(date), description))
            conn.commit()
            conn.close()
            st.success("Transaction Added Successfully!")
            st.balloons()
            st.cache_data.clear()        # Clear cache after adding new data

    # ------------------- ALL TRANSACTIONS (Edit + Delete) -------------------
    elif page == "📋 All Transactions":
        st.title("All Transactions")
        df = get_user_transactions(st.session_state.user_id)
        
        if not df.empty:
            for index, row in df.iterrows():
                col1, col2, col3, col4, col5, col6, col7 = st.columns([1,1,1,2,2,2,1])
                col1.write(row['date'])
                col2.write(row['type'].capitalize())
                col3.write(f"₹{row['amount']}")
                col4.write(row['category'])
                col5.write(row['description'] if row['description'] else "-")
                
                if col6.button("✏️ Edit", key=f"edit_{row['trans_id']}"):
                    st.session_state.edit_id = row['trans_id']
                    st.rerun()
                
                if col7.button("🗑️ Delete", key=f"del_{row['trans_id']}"):
                    conn = sqlite3.connect('expense.db')
                    conn.execute("DELETE FROM transactions WHERE trans_id = ?", (row['trans_id'],))
                    conn.commit()
                    conn.close()
                    st.success("Transaction Deleted!")
                    st.cache_data.clear()
                    st.rerun()
            
            # ==================== EDIT FORM ====================
            if st.session_state.edit_id:
                st.subheader("Edit Transaction")
                conn = sqlite3.connect('expense.db')
                trans = conn.execute("SELECT * FROM transactions WHERE trans_id = ?", 
                                   (st.session_state.edit_id,)).fetchone()
                conn.close()
                
                if trans:
                    new_type = st.radio("Type", ["Expense", "Income"], 
                                      index=0 if trans[2]=='expense' else 1, horizontal=True)
                    new_amount = st.number_input("Amount", value=trans[3])
                    new_category = st.selectbox("Category", 
                        ["Food","Transport","Rent","Shopping","Bills","Entertainment",
                         "Healthcare","Salary","Freelance","Investment","Others"], 
                        index= ["Food","Transport","Rent","Shopping","Bills","Entertainment",
                               "Healthcare","Salary","Freelance","Investment","Others"].index(trans[4]))
                    new_date = st.date_input("Date", datetime.strptime(trans[5], "%Y-%m-%d"))
                    new_desc = st.text_input("Description", value=trans[6] if trans[6] else "")
                    
                    col1, col2 = st.columns(2)
                    if col1.button("Update Transaction", type="primary"):
                        conn = sqlite3.connect('expense.db')
                        conn.execute('''UPDATE transactions SET type=?, amount=?, 
                                      category=?, date=?, description=? WHERE trans_id=?''',
                            (new_type.lower(), new_amount, new_category, str(new_date), new_desc, st.session_state.edit_id))
                        conn.commit()
                        conn.close()
                        st.success("Transaction Updated Successfully!")
                        st.session_state.edit_id = None
                        st.cache_data.clear()
                        st.rerun()
                    
                    if col2.button("Cancel"):
                        st.session_state.edit_id = None
                        st.rerun()
        else:
            st.info("No transactions found.")

    # ------------------- REPORTS & ANALYTICS -------------------
    elif page == "📊 Reports & Analytics":
        st.title("📊 Reports & Analytics")
        df = get_user_transactions(st.session_state.user_id)
        
        if not df.empty:
            income, expense, balance = get_summary_data(st.session_state.user_id)
            col1, col2 = st.columns(2)
            col1.metric("Total Income", f"₹{income:,.2f}")
            col2.metric("Total Expense", f"₹{expense:,.2f}")
            
            # Pie Chart
            st.subheader("Expense Distribution by Category")
            expense_df = df[df['type'] == 'expense']
            if not expense_df.empty:
                fig1 = px.pie(expense_df, values='amount', names='category', hole=0.4)
                st.plotly_chart(fig1, use_container_width=True)
            
            # Bar Chart
            st.subheader("Income vs Expense by Category")
            category_df = df.groupby(['category', 'type'])['amount'].sum().reset_index()
            if not category_df.empty:
                fig2 = px.bar(category_df, x='category', y='amount', color='type',
                             title="Category-wise Analysis")
                st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("Add some transactions to see reports and charts.")

    # ------------------- LOGOUT -------------------
    elif page == "🚪 Logout":
        st.session_state.logged_in = False
        st.session_state.edit_id = None
        st.rerun()