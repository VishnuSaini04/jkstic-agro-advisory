import requests
import streamlit as st

API = st.secrets.get('API_URL', 'http://localhost:8000')
st.set_page_config(page_title='JKSTIC Agro-Advisory', layout='wide')
st.title('JKSTIC Agro-Advisory: Farmer Friendly Cloud-Based Agricultural Advisory Service')
menu = st.sidebar.radio('Sections', [
    'Plant Disease Screening','Crop Advisory','Irrigation Advisory','Fertilizer Advisory','Package of Practices / GAP',
    'Organic Farming Guidance','Farm Equipment Information','Feedback / Expert Review','Limitations and Disclaimer'
])

if menu == 'Plant Disease Screening':
    f = st.file_uploader('Upload image', type=['jpg','jpeg','png'])
    if f:
        st.image(f)
        if st.button('Run Screening'):
            r = requests.post(f'{API}/predict', files={'file': (f.name, f.getvalue(), f.type)})
            result = r.json()
            st.session_state["feedback_scan"] = result.get("prediction_id") if result.get("history_saved") else None
            st.write(result)
elif menu == 'Crop Advisory':
    crop = st.text_input('Crop name', 'tomato')
    if st.button('Fetch Crop Advisory'):
        st.json(requests.get(f'{API}/crop-advisory/{crop}').json())
elif menu == 'Irrigation Advisory':
    crop = st.text_input('Crop for irrigation', 'maize')
    if st.button('Fetch Irrigation'):
        st.json(requests.get(f'{API}/irrigation-advisory/{crop}').json())
elif menu == 'Fertilizer Advisory':
    crop = st.text_input('Crop for fertilizer', 'wheat')
    if st.button('Fetch Fertilizer'):
        st.json(requests.get(f'{API}/fertilizer-advisory/{crop}').json())
elif menu == 'Package of Practices / GAP':
    st.info('PoP/GAP notes are integrated in crop advisory output.')
elif menu == 'Organic Farming Guidance':
    crop = st.text_input('Crop for organic guidance', 'rice')
    if st.button('Fetch Organic'):
        st.json(requests.get(f'{API}/organic-farming/{crop}').json())
elif menu == 'Farm Equipment Information':
    st.json(requests.get(f'{API}/equipment').json())
elif menu == 'Feedback / Expert Review':
    scan_id = st.session_state.get("feedback_scan")
    if not scan_id:
        st.info("Complete a new screening to provide feedback.")
        st.stop()
    with st.form('feedback'):
        data = {"image_id": scan_id, "user_feedback": st.selectbox("Rating", ["correct", "incorrect", "unsure", "other"]),
                "remarks": st.text_area("Comments", max_chars=500)}
        submit = st.form_submit_button('Submit')
    if submit:
        response = requests.post(f'{API}/feedback', json=data)
        if response.ok:
            st.session_state["feedback_scan"] = None
            st.success("Feedback saved.")
        else:
            st.error("Could not save feedback. Check your rating and comments.")
else:
    st.warning('AI-assisted advisory only. Not a final diagnosis. Expert validation and field testing are required.')
