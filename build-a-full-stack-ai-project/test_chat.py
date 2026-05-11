import requests

response = requests.post('http://localhost:8000/chat', json={
    'message': 'Hello world',
    'source_language': 'English',
    'target_language': 'Spanish',
    'proficiency_level': 'Intermediate',
    'weak_areas': ['articles', 'verb tense'],
    'current_topic': 'introductions',
    'history': []
})

print('Status:', response.status_code)
print('Response:', response.json())
