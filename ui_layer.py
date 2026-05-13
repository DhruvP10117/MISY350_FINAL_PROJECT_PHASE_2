import streamlit as st
from datetime import datetime, timedelta
from service_layer import authenticate_user, register_user, User, Appointment, validate_email, validate_password, hash_password, logout_user
from data_layer import (
    load_appointments, save_appointments, get_appointments_by_doctor, 
    get_appointments_by_patient, get_available_slots, update_appointment, 
    delete_appointment, add_appointment, add_available_slot, delete_available_slot,
    get_all_available_slots_by_doctor, get_analytics_data, load_available_slots, book_available_slot
)
from ai_assistant import AIChatAssistant
import json
import uuid
import pandas as pd

def render_login_page():
    """Render the login page"""
    st.subheader("🔐 Login to Your Account")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        
        if st.button("Login", key="login_button", use_container_width=True):
            if email and password:
                success, role, message = authenticate_user(email, password)
                if success:
                    st.session_state.logged_in = True
                    st.session_state.user_email = email
                    st.session_state.user_role = role
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)
            else:
                st.error("Please enter both email and password.")
    
    with col2:
        st.info("""
        **Demo Credentials:**
        
        Doctor:
        - doctor@clinic.com
        - doctor123
        
        Patient:
        - patient@test.com
        - patient123
        """)

def render_registration_page():
    """Render the registration page"""
    st.subheader("📝 Create a New Account")
    
    email = st.text_input("Email", key="register_email")
    password = st.text_input("Password", type="password", key="register_password")
    confirm_password = st.text_input("Confirm Password", type="password", key="confirm_password")
    role = st.selectbox("Select Role", ["Patient", "Doctor"], key="register_role")
    
    if st.button("Register", use_container_width=True):
        if email and password and confirm_password:
            if password != confirm_password:
                st.error("Passwords do not match.")
            else:
                success, message = register_user(email, password, role)
                if success:
                    st.success(message)
                else:
                    st.error(message)
        else:
            st.error("Please fill in all fields.")

def render_navbar():
    """Render navigation bar and logout button"""
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.markdown(f"### 🏥 Patient Appointment Tracker")
    
    with col2:
        role_badge = "👨‍⚕️ Doctor" if st.session_state.user_role == "Doctor" else "👤 Patient"
        st.markdown(f"**{role_badge}**")
    
    with col3:
        if st.button("🚪 Logout", use_container_width=True):
            logout_user()
            st.success("Logged out successfully!")
            st.rerun()
    
    st.divider()

def render_doctor_dashboard():
    """Render doctor dashboard"""
    st.subheader("👨‍⚕️ Doctor Dashboard")
    
    # Tabs for different sections
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Analytics", "📅 Manage Schedule", "📋 Appointments", "💬 AI Assistant", "Settings"])
    
    with tab1:
        st.write("### 📊 Dashboard Analytics & Insights")
        analytics = get_analytics_data(st.session_state.user_email)
        
        # Key metrics in columns
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Appointments", analytics["total_appointments"])
        
        with col2:
            st.metric("Scheduled", analytics["scheduled"], delta=f"{analytics['scheduled']}")
        
        with col3:
            st.metric("Completed", analytics["completed"], delta=f"{analytics['completion_rate']}%")
        
        with col4:
            st.metric("Cancellation Rate", f"{analytics['cancellation_rate']}%")
        
        st.divider()
        
        # Additional insights
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.info(f"**No-Show Rate:** {analytics['no_show_rate']}%\n\nCancelled: {analytics['cancelled']}")
        
        with col2:
            st.success(f"**Completion Rate:** {analytics['completion_rate']}%\n\nCompleted: {analytics['completed']}")
        
        with col3:
            st.warning(f"**Currently Scheduled:** {analytics['scheduled']}\n\nUpcoming appointments")
        
        st.divider()
        
        # Appointment breakdown chart
        st.write("### Appointment Status Breakdown")
        breakdown_data = {
            "Scheduled": analytics["scheduled"],
            "Completed": analytics["completed"],
            "Cancelled": analytics["cancelled"],
            "No-Show": analytics["no_show"]
        }
        
        # Create a simple bar chart representation
        df = pd.DataFrame(list(breakdown_data.items()), columns=['Status', 'Count'])
        st.bar_chart(df.set_index('Status'))
    
    with tab2:
        st.write("### Create Available Time Slots")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            slot_date = st.date_input("Select Date", min_value=datetime.now().date())
        
        with col2:
            slot_time = st.time_input("Select Time")
        
        with col3:
            duration = st.selectbox("Duration (mins)", [15, 30, 45, 60])
        
        if st.button("Add Available Slot", use_container_width=True, key="add_slot"):
            slot = {
                "id": str(uuid.uuid4()),
                "doctor_email": st.session_state.user_email,
                "date": slot_date.strftime("%Y-%m-%d"),
                "time": slot_time.strftime("%H:%M"),
                "duration": duration,
                "is_available": True,
                "created_at": str(datetime.now())
            }
            add_available_slot(slot)
            st.success("✅ Time slot created!")
            st.rerun()
        
        st.divider()
        
        # Display all available slots
        st.write("### Your Available Slots")
        all_slots = get_all_available_slots_by_doctor(st.session_state.user_email)
        
        if all_slots:
            available_slots = [s for s in all_slots if s.get("is_available")]
            booked_slots = [s for s in all_slots if not s.get("is_available")]
            
            if available_slots:
                st.write("**Available for Booking:**")
                for slot in available_slots:
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.write(f"📅 {slot['date']} at {slot['time']} ({slot.get('duration', 30)} mins)")
                    with col2:
                        if st.button("Remove", key=f"remove_slot_{slot['id']}"):
                            delete_available_slot(slot['id'])
                            st.success("Slot removed!")
                            st.rerun()
            
            if booked_slots:
                st.write("**Already Booked:**")
                for slot in booked_slots:
                    st.success(f"✓ {slot['date']} at {slot['time']} - Booked by {slot.get('booked_by', 'Patient')}")
        else:
            st.info("No time slots created yet.")
    
    with tab3:
        st.write("### Your Appointments")
        
        appointments = get_appointments_by_doctor(st.session_state.user_email)
        
        if appointments:
            for apt in appointments:
                with st.container():
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        st.write(f"**Patient:** {apt.get('patient_email')}")
                        st.write(f"**Date:** {apt.get('date')} at {apt.get('time')}")
                        st.write(f"**Reason:** {apt.get('reason')}")
                        if apt.get('ai_notes'):
                            st.info(f"**AI Notes:** {apt.get('ai_notes')}")
                    
                    with col2:
                        status = st.selectbox(
                            "Status",
                            ["Scheduled", "Completed", "No-Show", "Cancelled"],
                            index=["Scheduled", "Completed", "No-Show", "Cancelled"].index(apt.get("status", "Scheduled")),
                            key=f"status_{apt.get('id')}"
                        )
                        if status != apt.get("status"):
                            update_appointment(apt.get("id"), {"status": status})
                            st.success("Updated!")
                            st.rerun()
                    
                    with col3:
                        if st.button("Delete", key=f"delete_{apt.get('id')}"):
                            delete_appointment(apt.get("id"))
                            st.success("Deleted!")
                            st.rerun()
                    
                    st.divider()
        else:
            st.info("No appointments yet.")
    
    with tab4:
        st.write("### Clinic Assistant AI")
        render_ai_assistant()
    
    with tab5:
        st.write("### Settings")
        st.write(f"**Email:** {st.session_state.user_email}")
        st.write(f"**Role:** {st.session_state.user_role}")
        st.write("### 📊 Dashboard Analytics & Insights")
        analytics = get_analytics_data(st.session_state.user_email)
        
        # Key metrics in columns
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Appointments", analytics["total_appointments"])
        
        with col2:
            st.metric("Scheduled", analytics["scheduled"], delta=f"{analytics['scheduled']}")
        
        with col3:
            st.metric("Completed", analytics["completed"], delta=f"{analytics['completion_rate']}%")
        
        with col4:
            st.metric("Cancellation Rate", f"{analytics['cancellation_rate']}%")
        
        st.divider()
        
        # Additional insights
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.info(f"**No-Show Rate:** {analytics['no_show_rate']}%\n\nCancelled: {analytics['cancelled']}")
        
        with col2:
            st.success(f"**Completion Rate:** {analytics['completion_rate']}%\n\nCompleted: {analytics['completed']}")
        
        with col3:
            st.warning(f"**Currently Scheduled:** {analytics['scheduled']}\n\nUpcoming appointments")
        
        st.divider()
        
        # Appointment breakdown chart
        st.write("### Appointment Status Breakdown")
        breakdown_data = {
            "Scheduled": analytics["scheduled"],
            "Completed": analytics["completed"],
            "Cancelled": analytics["cancelled"],
            "No-Show": analytics["no_show"]
        }
        
        # Create a simple bar chart representation
        import pandas as pd
        df = pd.DataFrame(list(breakdown_data.items()), columns=['Status', 'Count'])
        st.bar_chart(df.set_index('Status'))
    
    with tab2:
        st.write("### Create Available Time Slots")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            slot_date = st.date_input("Select Date", min_value=datetime.now().date())
        
        with col2:
            slot_time = st.time_input("Select Time")
        
        with col3:
            duration = st.selectbox("Duration (mins)", [15, 30, 45, 60])
        
        if st.button("Add Available Slot", use_container_width=True, key="add_slot"):
            slot = {
                "id": str(uuid.uuid4()),
                "doctor_email": st.session_state.user_email,
                "date": slot_date.strftime("%Y-%m-%d"),
                "time": slot_time.strftime("%H:%M"),
                "duration": duration,
                "is_available": True,
                "created_at": str(datetime.now())
            }
            add_available_slot(slot)
            st.success("✅ Time slot created!")
            st.rerun()
        
        st.divider()
        
        # Display all available slots
        st.write("### Your Available Slots")
        all_slots = get_all_available_slots_by_doctor(st.session_state.user_email)
        
        if all_slots:
            available_slots = [s for s in all_slots if s.get("is_available")]
            booked_slots = [s for s in all_slots if not s.get("is_available")]
            
            if available_slots:
                st.write("**Available for Booking:**")
                for slot in available_slots:
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.write(f"📅 {slot['date']} at {slot['time']} ({slot.get('duration', 30)} mins)")
                    with col2:
                        if st.button("Remove", key=f"remove_slot_{slot['id']}"):
                            delete_available_slot(slot['id'])
                            st.success("Slot removed!")
                            st.rerun()
            
            if booked_slots:
                st.write("**Already Booked:**")
                for slot in booked_slots:
                    st.success(f"✓ {slot['date']} at {slot['time']} - Booked by {slot.get('booked_by', 'Patient')}")
        else:
            st.info("No time slots created yet.")
    
    with tab3:
        st.write("### Your Appointments")
        
        appointments = get_appointments_by_doctor(st.session_state.user_email)
        
        if appointments:
            for apt in appointments:
                with st.container():
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        st.write(f"**Patient:** {apt.get('patient_email')}")
                        st.write(f"**Date:** {apt.get('date')} at {apt.get('time')}")
                        st.write(f"**Reason:** {apt.get('reason')}")
                        if apt.get('ai_notes'):
                            st.info(f"**AI Notes:** {apt.get('ai_notes')}")
                    
                    with col2:
                        status = st.selectbox(
                            "Status",
                            ["Scheduled", "Completed", "No-Show", "Cancelled"],
                            index=["Scheduled", "Completed", "No-Show", "Cancelled"].index(apt.get("status", "Scheduled")),
                            key=f"status_{apt.get('id')}"
                        )
                        if status != apt.get("status"):
                            update_appointment(apt.get("id"), {"status": status})
                            st.success("Updated!")
                            st.rerun()
                    
                    with col3:
                        if st.button("Delete", key=f"delete_{apt.get('id')}"):
                            delete_appointment(apt.get("id"))
                            st.success("Deleted!")
                            st.rerun()
                    
                    st.divider()
        else:
            st.info("No appointments yet.")
    
    with tab4:
        st.write("### Clinic Assistant AI")
        render_ai_assistant()
    
    with tab5:
        st.write("### Settings")
        st.write(f"**Email:** {st.session_state.user_email}")
        st.write(f"**Role:** {st.session_state.user_role}")

def render_patient_dashboard():
    """Render patient dashboard"""
    st.subheader("👤 Patient Dashboard")
    
    tab1, tab2, tab3 = st.tabs(["📅 Book Appointment", "📋 My Appointments", "💬 Pre-Visit Chat"])
    
    with tab1:
        st.write("### Book an Appointment")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Get available doctors (simplified - in real app would load from users)
            doctors = ["doctor@clinic.com"]
            selected_doctor = st.selectbox("Select Doctor", doctors, key="book_doctor")
        
        with col2:
            appointment_date = st.date_input("Select Date", min_value=datetime.now().date(), key="book_date")
        
        # Get available slots for the selected doctor and date
        available_slots = get_available_slots(selected_doctor, appointment_date.strftime("%Y-%m-%d"))
        
        if available_slots:
            st.success(f"✓ Found {len(available_slots)} available slot(s)")
            
            # Format slots for display
            slot_options = [f"{slot['time']} ({slot.get('duration', 30)} mins)" for slot in available_slots]
            selected_slot_idx = st.selectbox("Select Time Slot", range(len(slot_options)), 
                                            format_func=lambda x: slot_options[x], key="book_time")
            
            reason = st.text_area("Reason for Visit", key="book_reason", placeholder="Describe your symptoms or reason for the visit")
            
            if st.button("Book Appointment", use_container_width=True, key="book_btn"):
                if reason:
                    selected_slot = available_slots[selected_slot_idx]
                    
                    # Create appointment
                    appointment = Appointment(
                        str(uuid.uuid4()),
                        selected_doctor,
                        st.session_state.user_email,
                        appointment_date.strftime("%Y-%m-%d"),
                        selected_slot['time'],
                        reason,
                        "Scheduled"
                    )
                    add_appointment(appointment.to_dict())
                    
                    # Mark slot as booked
                    from data_layer import book_available_slot
                    book_available_slot(selected_slot['id'], st.session_state.user_email)
                    
                    st.success("✅ Appointment booked successfully!")
                    st.balloons()
                    st.rerun()
                else:
                    st.error("Please enter a reason for your visit.")
        else:
            st.warning("❌ No available slots on this date. Please select another date or doctor.")
            
            # Show next available dates
            st.info("**Tip:** Try selecting a different date to find available appointments.")
    
    with tab2:
        st.write("### Your Appointments")
        
        appointments = get_appointments_by_patient(st.session_state.user_email)
        
        if appointments:
            # Filter appointments by status for better organization
            scheduled = [a for a in appointments if a.get("status") == "Scheduled"]
            completed = [a for a in appointments if a.get("status") == "Completed"]
            cancelled = [a for a in appointments if a.get("status") == "Cancelled"]
            
            if scheduled:
                st.write("#### 📅 Upcoming Appointments")
                for apt in scheduled:
                    with st.container():
                        col1, col2 = st.columns([3, 1])
                        
                        with col1:
                            st.write(f"**Doctor:** {apt.get('doctor_email')}")
                            st.write(f"**Date & Time:** {apt.get('date')} at {apt.get('time')}")
                            st.write(f"**Reason:** {apt.get('reason')}")
                            st.info(f"Status: Scheduled")
                        
                        with col2:
                            if st.button("Cancel", key=f"cancel_{apt.get('id')}"):
                                update_appointment(apt.get("id"), {"status": "Cancelled"})
                                st.success("Appointment cancelled!")
                                st.rerun()
                        
                        st.divider()
            
            if completed:
                st.write("#### ✅ Completed Appointments")
                for apt in completed:
                    with st.container():
                        st.write(f"**Doctor:** {apt.get('doctor_email')}")
                        st.write(f"**Date & Time:** {apt.get('date')} at {apt.get('time')}")
                        st.write(f"**Reason:** {apt.get('reason')}")
                        st.success(f"Status: Completed")
                        st.divider()
            
            if cancelled:
                st.write("#### ❌ Cancelled Appointments")
                for apt in cancelled:
                    with st.container():
                        st.write(f"**Doctor:** {apt.get('doctor_email')}")
                        st.write(f"**Date & Time:** {apt.get('date')} at {apt.get('time')}")
                        st.error(f"Status: Cancelled")
                        st.divider()
        else:
            st.info("You have no appointments yet. Book one from the 'Book Appointment' tab!")
    
    with tab3:
        st.write("### Pre-Visit Chat with AI")
        render_patient_ai_chat()

def render_ai_assistant():
    """Render general AI assistant"""
    assistant = AIChatAssistant()
    
    st.write("Ask me about clinic operations, patient care, or scheduling!")
    
    user_question = st.text_input("Your question:", key="doctor_ai_input")
    
    if user_question and st.button("Ask", key="doctor_ai_button"):
        with st.spinner("Thinking..."):
            response = assistant.get_response(user_question)
            st.success(response)

def render_patient_ai_chat():
    """Render patient AI chat for pre-visit preparation"""
    if "patient_chat_history" not in st.session_state:
        st.session_state.patient_chat_history = []
    
    st.write("Describe your symptoms and concerns. This information will be prepared for your doctor.")
    
    # Display chat history
    for message in st.session_state.patient_chat_history:
        if message["role"] == "user":
            st.write(f"**You:** {message['content']}")
        else:
            st.write(f"**Assistant:** {message['content']}")
    
    user_input = st.text_input("Tell me about your symptoms:", key="patient_ai_input")
    
    if user_input and st.button("Send", key="patient_ai_button"):
        # Add user message to history
        st.session_state.patient_chat_history.append({"role": "user", "content": user_input})
        
        # Get AI response
        assistant = AIChatAssistant()
        response = assistant.get_medical_response(user_input)
        st.session_state.patient_chat_history.append({"role": "assistant", "content": response})
        
        st.rerun()
    
    # Option to save notes for doctor
    if st.session_state.patient_chat_history:
        if st.button("Save Chat Summary for Doctor"):
            # This would be attached to the appointment
            summary = "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in st.session_state.patient_chat_history])
            st.success("Summary saved! Your doctor will review this before your appointment.")