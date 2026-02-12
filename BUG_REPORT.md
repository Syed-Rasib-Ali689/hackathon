# TB Diagnostic System - Bug Report

**Date:** February 12, 2026  
**Total Bugs Found:** 8 (4 HIGH, 3 MEDIUM, 1 LOW)

---

## Critical Issues (HIGH SEVERITY)

### BUG #1: Async/Await Bottleneck in diagnose() Endpoint
**File:** [app/api/endpoints.py](app/api/endpoints.py#L9)  
**Severity:** HIGH  
**Status:** UNFIXED

**Problem:**
- The `diagnose()` endpoint is defined as `async` but calls `service.run_pipeline()` which is a blocking synchronous call
- This blocks the FastAPI event loop during image processing (can take 5-10 seconds)
- Under high load, this will severely degrade API responsiveness for all concurrent requests

**Code:**
```python
@router.post("/diagnose")
async def diagnose(
    file: UploadFile = File(...),
    patient_data: str = Form(...)
):
    ...
    result = service.run_pipeline(content, patient_info)  # BLOCKING CALL!
```

**Solution:** Use `asyncio.to_thread()` to run the pipeline in a thread pool

---

### BUG #2: Invalid JSON Handling in diagnose() Endpoint
**File:** [app/api/endpoints.py](app/api/endpoints.py#L15)  
**Severity:** HIGH  
**Status:** UNFIXED

**Problem:**
- Line 15 does `patient_info = json.loads(patient_data)` without try/catch
- If the frontend sends malformed JSON, the endpoint crashes with JSONDecodeError
- No graceful error handling or user feedback

**Code:**
```python
patient_info = json.loads(patient_data)  # Can crash here!
```

**Solution:** Wrap in try/catch and return HTTP 400 Bad Request

---

### BUG #3: Missing Method in DiagnosticService
**File:** [app/services/diagnostic_service.py](app/services/diagnostic_service.py#L88)  
**Severity:** HIGH  
**Status:** UNFIXED

**Problem:**
- The endpoints.py calls `service.handle_chat()` but the method signature in llm_service.py is `get_chat_response()`
- While diagnostic_service.py does implement `handle_chat()`, it's inconsistently named
- This creates confusion and makes the API contract unclear

**Code Flow:**
```
endpoints.py: response = service.handle_chat(...)
diagnostic_service.py: return self.llm.get_chat_response(...)
llm_service.py: def get_chat_response(...) [CORRECT METHOD]
```

**Solution:** Standardize naming - either rename all to `handle_chat()` or `get_chat_response()`

---

### BUG #4: Unsafe Patient Data Access
**File:** [app/services/diagnostic_service.py](app/services/diagnostic_service.py#L65)  
**Severity:** HIGH  
**Status:** UNFIXED

**Problem:**
- Line 65: `patient_info.get("id", "Unknown")` assumes patient_info is a dict
- If JSON parsing fails or wrong format is sent, this will crash
- No validation of required fields (age, symptoms, id)

**Code:**
```python
record = {
    "patient_id": patient_info.get("id", "Unknown"),  # Crashes if patient_info is None
    ...
}
```

**Solution:** Validate patient_info structure at API entry point

---

## Medium Severity Issues

### BUG #5: Database Not Portable Across Platforms
**File:** [app/database/mock_db.py](app/database/mock_db.py#L7)  
**Severity:** MEDIUM  
**Status:** UNFIXED

**Problem:**
- Hardcoded Windows path with backslashes
- Will not work on Linux/macOS
- Makes application non-portable

**Code:**
```python
db_path="c:\\Users\\Admin\\New folder (2)\\app\\database\\history.json"
```

**Solution:** Use `os.path.join()` or `pathlib.Path` with relative paths

---

### BUG #6: Grad-CAM Generation Fails in Simulation Mode
**File:** [models/tb_model.py](models/tb_model.py#L119-L120)  
**Severity:** MEDIUM  
**Status:** DESIGN CHOICE (Handled gracefully)

**Problem:**
- `get_gradcam()` returns None if `self.has_weights == False`
- In simulation mode (without model weights), heatmap visualization is completely unavailable
- Users get no visual explanation of the diagnosis

**Code:**
```python
def get_gradcam(self, image_input, ...):
    if not HAS_TORCH or not self.has_weights:
        return None  # Silent failure!
```

**Impact:** Reduced diagnostic explainability in simulation mode  
**Status:** Handled gracefully (diagnostic_service.py catches None)

---

### BUG #7: Loose Image Validation (CXR Detection)
**File:** [app/services/data_loader.py](app/services/data_loader.py#L20-L27)  
**Severity:** MEDIUM  
**Status:** UNFIXED

**Problem:**
- `is_cxr()` only checks aspect ratio (0.5 to 2.5)
- Accepts any rectangular image (screenshots, photos, documents)
- No actual medical image verification
- Leads to false positives on non-CXR images

**Code:**
```python
def is_cxr(image):
    ratio = width / height
    if 0.5 < ratio < 2.5:  # Way too loose!
        return True
    return False
```

**Solution:** Add histogram analysis or image gradient checks for medical images

---

### BUG #8: Heatmap Base64 Serialization
**File:** [app/services/diagnostic_service.py](app/services/diagnostic_service.py#L39-L44)  
**Severity:** MEDIUM  
**Status:** POTENTIAL (May work but unsafe)

**Problem:**
- BytesIO buffer is written to but `seek(0)` is never called before reading
- PIL Image.save() advances file pointer to end
- base64 encoding might read an empty buffer
- Works by accident because code resets BytesIO immediately, but it's not explicit

**Code:**
```python
buffered = io.BytesIO()
heatmap_img.save(buffered, format="PNG")
heatmap_base64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
# Should have: buffered.seek(0) before encode!
```

**Solution:** Add `buffered.seek(0)` after save() for explicit clarity

---

## Low Severity Issues

### BUG #9: Non-Medical Image Acceptance
**File:** [app/services/data_loader.py](app/services/data_loader.py#L20-L27)  
**Severity:** LOW  
**Status:** ACKNOWLEDGED (Hackathon tradeoff)

**Problem:**
- Validation is intentionally loose per code comment: "Loosened validation to prevent UX friction during hackathon"
- System will process and diagnose non-medical images
- Creates misleading AI predictions on random images

**Impact:** False positive TB diagnoses on non-CXR images

---

## Summary

| Severity | Count | Priority |
|----------|-------|----------|
| HIGH     | 4     | FIX NOW  |
| MEDIUM   | 3     | FIX SOON |
| LOW      | 1     | NICE-TO-HAVE |

### Recommended Fixes by Priority:
1. **BUG #5** (DB paths) - 10 min fix, enables cross-platform support
2. **BUG #2** (JSON validation) - 5 min fix, prevents crashes
3. **BUG #4** (Patient data validation) - 5 min fix, prevents crashes
4. **BUG #3** (Naming consistency) - 5 min fix, improves code clarity
5. **BUG #1** (Async blocking) - 15 min fix, improves performance
6. **BUG #8** (Base64 safety) - 2 min fix, makes code safer
7. **BUG #7** (Image validation) - 20+ min fix, improves medical accuracy
8. **BUG #6** (Grad-CAM) - Limitation, not critical (works as designed)
