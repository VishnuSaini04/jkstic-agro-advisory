from fastapi import APIRouter, HTTPException
from backend.services.advisory_service import crops_index, crop_advisory, irrigation_advisory, fertilizer_advisory, organic_advisory, equipment_info

router = APIRouter()


@router.get('/crops')
def crops():
    return {'crops': crops_index()}


@router.get('/crop-advisory/{crop_name}')
def get_crop(crop_name: str):
    item = crop_advisory(crop_name)
    if not item:
        raise HTTPException(404, 'Crop not found')
    return item


@router.get('/irrigation-advisory/{crop_name}')
def get_irrigation(crop_name: str):
    item = irrigation_advisory(crop_name)
    if not item:
        raise HTTPException(404, 'Crop not found')
    return item


@router.get('/fertilizer-advisory/{crop_name}')
def get_fert(crop_name: str):
    item = fertilizer_advisory(crop_name)
    if not item:
        raise HTTPException(404, 'Crop not found')
    return item


@router.get('/organic-farming/{crop_name}')
def get_org(crop_name: str):
    item = organic_advisory(crop_name)
    if not item:
        raise HTTPException(404, 'Crop not found')
    return item


@router.get('/equipment')
def get_eq():
    return equipment_info()
