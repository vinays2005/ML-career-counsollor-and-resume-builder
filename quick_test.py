import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from utils.ocr_resume_builder import OCRResumeBuilder

# Initialize builder
builder = OCRResumeBuilder()

# Test with simple data
test_data = {
    'personal_info': {'name': 'Vinay Sutar', 'email': 'vinay@test.com', 'phone': '1234567890', 'location': 'Goa'},
    'professional': {'title': 'Developer', 'about': 'Test about'},
    'skills': ['Python', 'JavaScript'],
    'education': 'BCA',
    'projects': 'Test project',
    'interests': 'Coding',
    'github': 'github.com/vinay',
    'experience': []
}

print("\n🔧 Testing template1...")
result = builder.build_resume(test_data, template='template1')

if result['success']:
    print(f"✅ SUCCESS! HTML length: {len(result['html'])}")
    with open('quick_test_output.html', 'w', encoding='utf-8') as f:
        f.write(result['html'])
    print("✅ Saved to quick_test_output.html")
    print("\n📋 First 500 chars of HTML:")
    print(result['html'][:500])
else:
    print(f"❌ FAILED: {result.get('error')}")