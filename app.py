import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# 1. Page Layout Configuration
st.set_page_config(page_title="LOB Production Planner", layout="wide")

st.title("🏭 Line of Balance (LOB) Production Planner")
st.write("An advanced industrial engineering application to calculate Event Times, evaluate buffer stock, analyze shortages, and generate production charts.")

# --- SIDEBAR: GLOBAL PRODUCTION INPUTS ---
st.sidebar.header("⏱️ Global Parameters")
planning_rate = st.sidebar.number_input("Planning Rate ($R_p$ - Units/Month)", min_value=0.1, value=2.0, step=0.1)
actual_rate = st.sidebar.number_input("Actual Rate ($R_a$ - Units/Month)", min_value=0.1, value=1.0, step=0.1)
time_of_study = st.sidebar.number_input("Time of Study ($T_s$ - Months)", min_value=0.1, value=2.0, step=0.1)
days_per_month = st.sidebar.number_input("Working Days Per Month (Conversion Factor)", min_value=1, value=25, step=1)
actual_delay = st.sidebar.number_input("Actual Rate Commencement Delay (Months)", min_value=0.0, value=1.0, step=0.1)

# --- INTERACTIVE PRODUCTION DATA TABLE ---
st.header("📋 Production Sequence Input Table")
st.write("Modify baseline fields below. Use the drop-down menu in the **Sources** column to assign specific LOB production symbols.")

# Baseline example dataset mapped to your engineering symbols
default_data = {
    'Event Sequence': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    'Principle Event (Process)': [
        'Raw material part (a)', 'Raw material part (b)', 'Manuf. of part (a)', 
        'Manuf. of part (b)', 'Purchased raw mat. (II)', 'Subassembly (a,b)', 
        'Manuf. of Part (II)', 'Start of assembly (I, II)', 'Final assembly', 'Shipment'
    ],
    'Sources': ['Purchased', 'Purchased', 'Company', 'Company', 'Purchased', 'Subassembly', 'Company', 'Subassembly', 'Final Assembly', 'Transportation'],
    'Lead Time (Days)': [40, 40, 35, 35, 33, 27, 25, 15, 5, 0],
    'Volume Number': [7, 11, 10, 7, 10, 4, 8, 3, 1, 1]
}
df_raw = pd.DataFrame(default_data)

# Advanced column configuration with all 6 academic LOB symbols as selection options
ui_column_configuration = {
    "Event Sequence": st.column_config.NumberColumn(
        "Event Sequence",
        help="The numerical order of your assembly line events.",
        width="medium",
        format="%d"
    ),
    "Principle Event (Process)": st.column_config.TextColumn(
        "Principle Event (Process)",
        help="Description of the operation step.",
        width="large"
    ),
    "Sources": st.column_config.SelectboxColumn(
        "Sources",
        help="Production symbol category representing the type of operation.",
        width="medium",
        options=["Purchased", "Company", "Subassembly", "Inspection", "Final Assembly", "Transportation"]
    ),
    "Lead Time (Days)": st.column_config.NumberColumn(
        "Lead Time (Days)",
        help="Backward days relative to shipping.",
        width="medium",
        format="%d"
    ),
    "Volume Number": st.column_config.NumberColumn(
        "Volume Number",
        help="Current available buffer stock unit count.",
        width="medium",
        format="%d"
    )
}

# Render the optimized, bounded data editor
edited_df = st.data_editor(
    df_raw, 
    num_rows="dynamic", 
    column_config=ui_column_configuration,
    use_container_width=False
)

# --- PRODUCTION PLANNING CALCULATIONS ENGINE ---
if not edited_df.empty:
    # 1. Event Time Calculation
    edited_df['Event Time (Months)'] = edited_df['Lead Time (Days)'] / days_per_month
    
    # 2. Required LOB Quantity Calculation
    edited_df['Required LOB Quantity'] = planning_rate * (time_of_study + edited_df['Event Time (Months)'])
    
    # 3. Balance Assessment
    edited_df['Balance Status (Units)'] = edited_df['Volume Number'] - edited_df['Required LOB Quantity']
    
    # Display calculated analytical matrix
    st.header("🧮 Analytical Production Matrix (Outputs)")
    st.dataframe(edited_df[['Event Sequence', 'Principle Event (Process)', 'Sources', 'Lead Time (Days)', 'Event Time (Months)', 'Volume Number', 'Required LOB Quantity', 'Balance Status (Units)']], use_container_width=True)

    # Key Performance Indicators & Management Alerts
    st.header("🔍 Production Bottleneck Analysis")
    shortages = edited_df[edited_df['Balance Status (Units)'] < 0]
    total_shortages = len(shortages)
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Events Tracked", len(edited_df))
    col2.metric("Critical Nodes (Shortages)", total_shortages, delta=f"-{total_shortages}" if total_shortages > 0 else "0", delta_color="inverse")
    
    if total_shortages > 0:
        worst_row = shortages.loc[shortages['Balance Status (Units)'].idxmin()]
        col3.error(f"Maximum Deficit: Event {worst_row['Event Sequence']} with a shortage of {abs(worst_row['Balance Status (Units)']):.2f} Units.")
    else:
        col3.success("System Balance Achieved: No logistical or assembly shortages identified.")

    # --- THREE PRODUCTION CHART TABS ---
    st.header("📈 Line of Balance Graphical Outputs")
    tab1, tab2, tab3 = st.tabs(["📉 1. Objective Chart", "📊 2. Gantt Chart (LOB)", "⛓️ 3. Operation Chart"])

    # ---------------------------------------------------------
    # TAB 1: Objective Chart
    # ---------------------------------------------------------
    with tab1:
        st.subheader("Objective Chart (Delivery Schedule)")
        st.caption("Visualizes cumulative deliveries over time. Plots specific sequence milestones based on their respective calculated Event Times.")
        
        time_axis = np.linspace(0, time_of_study + 3, 100)
        planning_curve = planning_rate * time_axis
        actual_curve = np.where(time_axis >= actual_delay, actual_rate * (time_axis - actual_delay), 0)

        fig1, ax1 = plt.subplots(figsize=(10, 5))
        ax1.plot(time_axis, planning_curve, label=f'Planning Rate ({planning_rate} Units/Month)', color='darkblue', linewidth=2)
        ax1.plot(time_axis, actual_curve, label=f'Actual Rate ({actual_rate} Units/Month)', color='crimson', linewidth=2, linestyle='--')
        
        for idx, row in edited_df.iterrows():
            ev_seq = row['Event Sequence']
            ev_time = row['Event Time (Months)']
            target_time = time_of_study + ev_time
            target_units = planning_rate * target_time
            ax1.scatter(target_time, target_units, color='purple', s=35, zorder=3)
            
            if ev_seq in [1, 6, 10]:
                ax1.annotate(f"Ev {ev_seq}", xy=(target_time, target_units), xytext=(5, -5), textcoords='offset points', fontsize=8, color='purple', fontweight='bold')

        ax1.axvline(x=time_of_study, color='gray', linestyle=':', label=f'Time of Study ({time_of_study} Months Checkpoint)')
        ax1.set_xlabel('Time (Months) / [Time of Study + Event Time]')
        ax1.set_ylabel('Cumulative Production Units')
        ax1.legend(loc='upper left')
        ax1.grid(True, linestyle='--', alpha=0.5)
        st.pyplot(fig1)

    # ---------------------------------------------------------
    # TAB 2: Gantt Chart / LOB Comparison
    # ---------------------------------------------------------
    with tab2:
        st.subheader("Gantt Target Line vs. On-Hand Stock (Volume Number)")
        st.caption("Bar chart showing current stock quantities at each operation compared against the calculated step-line target threshold.")
        
        fig2, ax2 = plt.subplots(figsize=(11, 5))
        x_indices = edited_df['Event Sequence']
        bar_width = 0.4
        
        ax2.bar(x_indices - bar_width/2, edited_df['Volume Number'], width=bar_width, 
                label='Current Inventory (Volume Number)', color='teal', alpha=0.8)
        
        ax2.step(x_indices, edited_df['Required LOB Quantity'], where='mid', 
                 label='Required Line of Balance (LOB Target Line)', color='darkred', linewidth=2.5, marker='o')
        
        ax2.set_xlabel('Event Sequence Number')
        ax2.set_ylabel('Quantities (Units)')
        ax2.set_xticks(x_indices)
        ax2.legend(loc='upper right')
        ax2.grid(True, axis='y', linestyle=':', alpha=0.5)

        for idx, row in edited_df.iterrows():
            if row['Balance Status (Units)'] < 0:
                ax2.annotate(f"Deficit:\n{row['Balance Status (Units)']:.1f}", 
                             xy=(row['Event Sequence'], row['Volume Number']),
                             xytext=(0, 6), textcoords='offset points',
                             ha='center', va='bottom', color='red', fontweight='bold', fontsize=8)
        st.pyplot(fig2)

    # ---------------------------------------------------------
    # TAB 3: Operation Chart (Handles all 6 Dynamic Symbols)
    # ---------------------------------------------------------
    with tab3:
        st.subheader("Operation Flow Chart Network Diagram")
        st.caption("Structural dependency diagram mapping component subassemblies backward along the Lead Time timeline.")
        
        fig3, ax3 = plt.subplots(figsize=(12, 6))
        
        # Grid layout height layers mapping the topology setup cleanly
        y_positions = {1: 4, 3: 4, 2: 2, 4: 2, 6: 3, 5: 0, 7: 0, 8: 1.5, 9: 1.5, 10: 1.5}
        connections = [(1, 3), (2, 4), (3, 6), (4, 6), (5, 7), (6, 8), (7, 8), (8, 9), (9, 10)]
        
        max_lt = edited_df['Lead Time (Days)'].max() if not edited_df.empty else 40
        ax3.set_xlim(max_lt + 5, -5) 
        ax3.set_ylim(-1, 5)
        ax3.set_xlabel('Lead Time Backwards Tracker (Days Before Shipping)')
        
        # Draw dependency bridge lines
        for start, end in connections:
            if start in edited_df['Event Sequence'].values and end in edited_df['Event Sequence'].values:
                s_lt = edited_df.loc[edited_df['Event Sequence'] == start, 'Lead Time (Days)'].values[0]
                e_lt = edited_df.loc[edited_df['Event Sequence'] == end, 'Lead Time (Days)'].values[0]
                ax3.plot([s_lt, e_lt], [y_positions.get(start, 2), y_positions.get(end, 2)], color='black', linestyle='-', linewidth=1.2, zorder=1)

        # Map markers and specific color schemes dynamically for all 6 handwritten symbols
        for idx, row in edited_df.iterrows():
            seq = row['Event Sequence']
            lt_days = row['Lead Time (Days)']
            y_pos = y_positions.get(seq, 2)
            source = row['Sources']
            
            # Match layout conditions based on your handwritten lookup table
            if source == 'Purchased':
                marker_shape = '>'       # Triangle: Inventory and Purchased
                node_color = 'orange'
            elif source == 'Company':
                marker_shape = 'o'       # Circle: Process and Company
                node_color = 'lightblue'
            elif source == 'Subassembly':
                marker_shape = 'H'       # Hexagon: Subassembly and start of assembly
                node_color = 'lightgreen'
            elif source == 'Inspection':
                marker_shape = 's'       # Square: Inspection
                node_color = 'plum'
            elif source == 'Final Assembly':
                marker_shape = 'p'       # Pentagon: Final Assembly (Hatched Circle fallback)
                node_color = 'pink'
            elif source == 'Transportation':
                marker_shape = 'X'       # Cross/Arrow: Transportation / Shipment
                node_color = 'gold'
            else:
                marker_shape = 'd'       # Default Diamond fallback
                node_color = 'lightgray'
            
            ax3.scatter(lt_days, y_pos, s=550, marker=marker_shape, color=node_color, edgecolors='black', zorder=2)
            ax3.text(lt_days, y_pos, str(seq), ha='center', va='center', fontweight='bold', fontsize=9, zorder=3)
            ax3.text(lt_days, y_pos - 0.4, f"Ev {seq}\n({lt_days} Days)", ha='center', va='top', fontsize=8, color='darkblue')

        ax3.get_yaxis().set_visible(False)
        st.pyplot(fig3)

else:
    st.warning("The input dataframe matrix is empty. Please feed operational rows to compile metrics.")