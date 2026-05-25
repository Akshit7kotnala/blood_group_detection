# API Guide

## GET `/`

Serves the frontend page.

## GET `/health`

Returns a small health response:

```json
{
  "status": "ok",
  "models_loaded": 4,
  "total_models": 4
}
```

## GET `/status`

Returns overall backend state and model metadata.

## GET `/models`

Returns class labels and per-model configuration information.

## POST `/predict`

Uploads one fingerprint image and returns predictions from every model plus one consensus result.

### Request

Use multipart form data with one field:

- `file`: image file

### Response fields

- `request_id`
- `filename`
- `file_size`
- `image_info`
- `predictions`
- `consensus`
- `processing_time`
