import json
import re

from fastapi.testclient import TestClient

import predictor
from backend.main import app as legacy_app
from backend.services import prediction_service
from backend.services.advisory_service import guide_crop_key
from main import app
from ml.class_names import readable_label

client = TestClient(app)


def test_single_application_and_models():
    assert app is legacy_app
    assert prediction_service.models is predictor.models
    assert len(predictor.idx_to_class) == len(predictor.SOLUTIONS) == 43
    assert set(predictor.idx_to_class) == set(predictor.SOLUTIONS)
    assert len(predictor.main_model.blocks[6]._forward_hooks) == 1


def test_website_and_advisories_share_the_same_server():
    home = client.get('/')
    assert home.status_code == 200
    assert 'predictBtn' in home.text and "fetch('/predict'" in home.text
    assert client.get('/static/style.css').status_code == 200
    assert client.get('/classes').json()['classes'] == predictor.idx_to_class
    assert 'tomato' in client.get('/crops').json()['crops']
    for path in ('crop-advisory', 'irrigation-advisory', 'fertilizer-advisory', 'organic-farming'):
        assert client.get(f'/{path}/tomato').json()['crop'] == 'Tomato'
    assert client.get('/equipment').status_code == 200
    assert client.get('/crop-advisory/unknown').status_code == 404


def test_health():
    r = client.get('/health')
    assert r.status_code == 200
    assert r.json()['status'] == 'ok'
    assert r.json()['model_status'] == 'loaded'
    assert 'message' in r.json()


def test_homepage_has_working_anchors_images_and_scanner_controls():
    html = client.get('/').text
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids))
    for target in re.findall(r'<a [^>]*href="#([^"]+)"', html):
        assert target in ids
    assert {'home', 'detect', 'crops', 'advisory', 'how', 'about', 'feedback'} <= set(ids)
    assert {'cameraInput', 'fileInput', 'predictBtn', 'preview', 'uploadArea', 'result'} <= set(ids)
    assert 'capture="environment"' in html
    assert 'green-rice-field-with-cottages-and-early-morning-trees-photo.jpg' in html
    photo = re.search(r'<img class="farm-scene" src="([^"]+)"', html).group(1)
    assert client.get(photo).headers['content-type'] == 'image/jpeg'
    for asset in ('advisory-topics.webp', 'leaf-scan.webp'):
        assert client.get(f'/static/{asset}').headers['content-type'] == 'image/webp'
    assert {'homeUpload', 'homeCamera', 'cropSearch'} <= set(ids)
    assert 'aria-label="Mobile navigation"' in html
    assert {'scanReport', 'reportPages', 'includeImages', 'saveReport', 'printReport'} <= set(ids)
    assert 'Download HTML' in html and 'Print / save PDF' in html


def test_report_field_practices_are_mapped_for_all_model_crops():
    from backend.services.advisory_service import add_report_notes
    cards = [{'plant': readable_label(name).partition(' - ')[0]} for name in predictor.idx_to_class]
    add_report_notes(cards)
    assert all(card['field_practice'] for card in cards)
    assert all(set(card) == {'plant', 'field_practice'} for card in cards)


def test_homepage_separates_model_coverage_from_available_guides():
    html = client.get('/').text
    crops = html.split('id="crops"')[1].split('</section>')[0]
    assert crops.count('<summary>') == 15
    assert crops.count('<li>') == len(predictor.idx_to_class)
    assert 'No disease labels' in crops
    assert 'Wheat' not in crops and 'Rice' not in crops
    guides = json.loads(re.search(r'const guideCrops = (.*);', html).group(1))
    assert 'wheat' in guides['fertilizer-advisory']
    assert 'rice' in guides['organic-farming']
    for route, names in guides.items():
        assert f'data-guide="{route}"' in html
        for name in names:
            assert client.get(f'/{route}/{name}').json()['crop'].lower() == name


def test_complete_crop_guides_and_shared_summaries():
    available = client.get('/crops').json()['crops']
    required = {
        'apple', 'bell pepper', 'blueberry', 'cashew', 'cherry', 'grape', 'maize',
        'orange', 'peach', 'potato', 'raspberry', 'rice', 'soybean', 'squash',
        'strawberry', 'tomato', 'wheat',
    }
    assert required <= set(available)
    assert sorted(set(available)) == available
    for crop in available:
        overview = client.get(f'/crop-advisory/{crop}').json()
        water = client.get(f'/irrigation-advisory/{crop}').json()
        nutrients = client.get(f'/fertilizer-advisory/{crop}').json()
        organic = client.get(f'/organic-farming/{crop}').json()
        for record in (overview, water, nutrients, organic):
            assert record['crop'].lower() == crop
            assert record['sources']
            for source in record['sources']:
                assert source['title'] and source['url'].startswith('https://')
        for field in ('climate', 'soil', 'planting_material', 'sowing_period',
                      'harvesting_period', 'jk_region_notes', 'field_checks',
                      'post_harvest', 'pop_gap_notes'):
            assert overview[field].strip()
        assert overview['irrigation_notes'] == water['general_guidance']
        assert overview['fertilizer_notes'] == nutrients['general_nutrient_guidance']
        assert overview['organic_farming_notes'] == organic['guidance']
        assert overview['jk_region_notes'] == water['jk_region_notes']
        assert overview['field_checks'] == organic['field_checks']
        assert len(water['stages']) >= 3
        assert all(stage and advice for stage, advice in water['stages'].items())
        assert water['conservation'] and water['critical_stages']
        assert nutrients['timing'] and nutrients['deficiency_check'] and nutrients['organic_option']
        assert 'soil test' in nutrients['disclaimer'].lower()
        assert organic['field_practice']


def test_guide_aliases_and_unknown_crops():
    for route in ('crop-advisory', 'irrigation-advisory', 'fertilizer-advisory', 'organic-farming'):
        for alias, name in [('Grapes', 'Grape'), ('corn', 'Maize'), ('paddy', 'Rice'),
                            ('Pepper,_bell', 'Bell pepper'), ('capsicum', 'Bell pepper'),
                            ('bell-pepper', 'Bell pepper'), ('Cherry_(including_sour)', 'Cherry'),
                            ('Soyabean', 'Soybean'), ('zucchini', 'Squash'), ('sweet orange', 'Orange')]:
            assert client.get(f'/{route}/{alias}').json()['crop'] == name
        assert client.get(f'/{route}/missing-crop').status_code == 404


def test_every_screening_crop_has_a_guide_and_correct_label_coverage():
    html = client.get('/').text
    guides = json.loads(re.search(r'const guideCrops = (.*);', html).group(1))
    coverage = json.loads(re.search(r'const guideConditions = (.*);', html).group(1))
    available = client.get('/crops').json()['crops']
    expected = {guide_crop_key(readable_label(label).partition(' - ')[0])
                for label in predictor.idx_to_class}
    assert all(crops == available for crops in guides.values())
    assert set(coverage) == expected <= set(available)
    assert set(re.findall(r'data-crop="([^"]+)"', html)) == expected
    assert f'{len(available)} crop guides' in html
    assert f'Leaf screening covers {len(expected)} crops' in html
    assert set(coverage).isdisjoint({'wheat', 'rice'})
    assert {name for name, labels in coverage.items() if labels == ['Healthy']} == {
        'blueberry', 'raspberry', 'soybean',
    }
    assert coverage['orange'] == ['Citrus greening']
    assert coverage['squash'] == ['Powdery Mildew']
    assert 'Healthy' in coverage['bell pepper'] and 'Healthy' in coverage['cherry']


def test_equipment_guide_is_reference_only():
    data = client.get('/equipment').json()
    assert data['module_status'] == 'reference'
    assert data['hiring_service']['url'] == 'https://agrimachinery.nic.in/Index/farmsapp'
    assert data['items']
    for item in data['items']:
        assert item['name'] and item['category'] and item['crops']
        assert item['use'] and item['check'] and item['sources']
        assert not {'contact', 'rental_rate', 'availability_window'}.intersection(item)
