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
            st.write(r.json())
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
    with st.form('feedback'):
        data = {k: st.text_input(k) for k in ['image_id','crop','location','predicted_class','user_feedback','expert_label','remarks']}
        submit = st.form_submit_button('Submit')
    if submit:
        st.json(requests.post(f'{API}/feedback', json=data).json())
else:
    st.warning('AI-assisted advisory only. Not a final diagnosis. Expert validation and field testing are required.')
