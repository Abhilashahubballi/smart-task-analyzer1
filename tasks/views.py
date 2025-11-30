import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from .scoring import calculate_task_score, detect_cycle, WEIGHTS
from django.views.decorators.http import require_POST, require_GET
from pathlib import Path

# Simple persistent store for learning adjustments (weights)
LEARNING_FILE = Path(__file__).resolve().parent / 'learning.json'
if LEARNING_FILE.exists():
    try:
        LEARNING = json.loads(LEARNING_FILE.read_text())
        WEIGHTS.update(LEARNING.get('weights', {}))
    except Exception:
        LEARNING = {}
else:
    LEARNING = {}

@csrf_exempt
@require_POST
def analyze(request):
    try:
        payload = json.loads(request.body)
    except Exception:
        return HttpResponseBadRequest('Invalid JSON')

    tasks = payload if isinstance(payload, list) else payload.get('tasks', [])
    # validate tasks -> ensure keys
    results = []
    for t in tasks:
        score, explanation = calculate_task_score(t, all_tasks=tasks)
        t_copy = t.copy()
        t_copy['score'] = score
        t_copy['explanation'] = explanation
        results.append(t_copy)

    # sort by score desc
    results.sort(key=lambda x: x.get('score', 0), reverse=True)

    # attach cycle info
    has_cycle = detect_cycle(tasks)
    meta = {'has_cycle': has_cycle}
    return JsonResponse({'meta': meta, 'results': results}, safe=False)

@csrf_exempt
@require_GET
def suggest(request):
    # For demo: expects tasks as JSON in query parameter 'tasks' (url-encoded)
    tasks_param = request.GET.get('tasks') or '[]'
    try:
        tasks = json.loads(tasks_param)
    except Exception:
        tasks = []

    scored = []
    for t in tasks:
        score, explanation = calculate_task_score(t, all_tasks=tasks)
        scored.append({**t, 'score': score, 'explanation': explanation})

    scored.sort(key=lambda x: x['score'], reverse=True)
    top3 = scored[:3]
    # create human explanations
    suggestions = []
    for t in top3:
        suggestions.append({
            'title': t.get('title'),
            'score': t.get('score'),
            'reason': t.get('explanation')
        })
    return JsonResponse({'suggestions': suggestions})

@csrf_exempt
@require_POST
def feedback(request):
    # Accept JSON: { "weights": {"urgency":0.6, ...}, "useful": [task ids/titles] }
    try:
        payload = json.loads(request.body)
    except Exception:
        return HttpResponseBadRequest('Invalid JSON')
    weights = payload.get('weights')
    useful = payload.get('useful', [])
    # update WEIGHTS and persist
    if isinstance(weights, dict):
        WEIGHTS.update(weights)
    LEARNING['weights'] = WEIGHTS
    LEARNING['useful'] = useful
    LEARNING_FILE.write_text(json.dumps(LEARNING, indent=2))
    return JsonResponse({'status': 'ok', 'weights': WEIGHTS})
# api commit 
