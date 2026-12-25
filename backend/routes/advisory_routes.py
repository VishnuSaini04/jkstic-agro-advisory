from fastapi import APIRouter, HTTPException

from backend.services.advisory_service import advisory_for_crop, crops_index, equipment_info

router = APIRouter()


@router.get('/crops')
def crops():
    return {'crops': crops_index()}


def _guide(guide: str, crop_name: str):
    item = advisory_for_crop(guide, crop_name)
    if not item:
        raise HTTPException(404, 'Crop not found')
    return item


@router.get('/crop-advisory/{crop_name}')
def get_crop(crop_name: str):
    return _guide("crop-advisory", crop_name)


@router.get('/irrigation-advisory/{crop_name}')
def get_irrigation(crop_name: str):
    return _guide("irrigation-advisory", crop_name)


@router.get('/fertilizer-advisory/{crop_name}')
def get_fert(crop_name: str):
    return _guide("fertilizer-advisory", crop_name)


@router.get('/organic-farming/{crop_name}')
def get_org(crop_name: str):
    return _guide("organic-farming", crop_name)


@router.get('/equipment')
def get_eq():
    return equipment_info()
