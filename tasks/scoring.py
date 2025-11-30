from datetime import date, datetime, timedelta

# Simple holiday list for Date Intelligence (YYYY-MM-DD)
HOLIDAYS = {
    '2025-01-26', '2025-08-15', '2025-10-02', # sample holidays
}

# Default configurable weights (learning system can update these)
WEIGHTS = {
    'urgency': 0.5,
    'importance': 0.3,
    'effort': 0.1,
    'dependency': 0.1
}

def is_holiday(d: date):
    return d.strftime('%Y-%m-%d') in HOLIDAYS

def business_days_until(due: date, today: date = None):
    if today is None:
        today = date.today()
    # Count business days excluding weekends and holidays
    days = 0
    step = timedelta(days=1)
    cur = today
    while cur < due:
        cur += step
        if cur.weekday() >= 5:  # Saturday=5 Sunday=6
            continue
        if is_holiday(cur):
            continue
        days += 1
    return days

def calculate_task_score(task_data, weights=None, all_tasks=None):
    """Return a score (higher means more priority) and an explanation."""
    if weights is None:
        weights = WEIGHTS
    explanation = []
    score = 0.0

    # Normalize inputs with safe defaults and validation
    title = task_data.get('title', 'Untitled')
    try:
        due = task_data.get('due_date')
        if isinstance(due, str):
            due = datetime.strptime(due, '%Y-%m-%d').date()
    except Exception:
        # invalid date -> treat as far future (low urgency)
        due = date.max

    importance = task_data.get('importance', 5)
    try:
        importance = int(importance)
    except Exception:
        importance = 5

    estimated_hours = task_data.get('estimated_hours', 1)
    try:
        estimated_hours = int(estimated_hours)
    except Exception:
        estimated_hours = 1

    # 1. Urgency: use business days until due. Past due -> big boost.
    today = date.today()
    if due == date.max:
        urgency_factor = 0.0
        explanation.append('Invalid or missing due date -> low urgency')
    else:
        days = (due - today).days
        if days < 0:
            # overdue - huge boost; consider how many days overdue
            urgency_factor = 1.0 + min(30, abs(days)) / 30.0
            explanation.append(f'Overdue by {abs(days)} days')
        else:
            bd = business_days_until(due, today)
            # urgency decreases as bd increases; invert scale
            urgency_factor = max(0.0, 1.0 - (bd / 30.0))  # within 30 business days considered
            explanation.append(f'{bd} business days until due')

    score += urgency_factor * 100 * weights.get('urgency', 0.5)

    # 2. Importance: scale 1-10 -> normalized 0-1
    importance_norm = max(0, min(10, importance)) / 10.0
    score += importance_norm * 100 * weights.get('importance', 0.3)
    explanation.append(f'Importance {importance}/10')

    # 3. Effort: prefer quick wins (lower estimated_hours yields higher contribution)
    # We'll compute effort_score = 1 / (1 + hours) (so 0.5 for 1 hour, 0.25 for 3 hours)
    effort_score = 1.0 / (1.0 + max(0, estimated_hours))
    score += effort_score * 100 * weights.get('effort', 0.1)
    explanation.append(f'Estimated hours: {estimated_hours}')

    # 4. Dependencies: tasks that block others should be higher priority.
    dep_bonus = 0.0
    if all_tasks and isinstance(all_tasks, list):
        # count how many tasks depend on this one (by title or id)
        my_id = task_data.get('id') or task_data.get('title')
        count_blocking = 0
        for t in all_tasks:
            deps = t.get('dependencies') or []
            # dependencies might be numeric ids or titles
            if my_id in deps or t.get('id') in deps or t.get('title') in deps:
                count_blocking += 1
        dep_bonus = min(5, count_blocking) / 5.0  # up to 1.0
    else:
        # Also give a small boost if this task has dependencies (needs to be completed after its deps are done)
        if task_data.get('dependencies'):
            dep_bonus = 0.2

    score += dep_bonus * 100 * weights.get('dependency', 0.1)
    explanation.append(f'Dependency bonus: {dep_bonus:.2f}')

    # final normalized numeric score
    return round(score, 2), '; '.join(explanation)

# Utility: simple cycle detection for dependency graph (titles or IDs)
def detect_cycle(tasks):
    # Build adjacency from id/title to list of deps
    id_map = {}
    for t in tasks:
        tid = t.get('id') or t.get('title')
        id_map[tid] = [d for d in (t.get('dependencies') or [])]

    visited = set()
    rec_stack = set()

    def dfs(node):
        if node not in id_map:
            return False
        visited.add(node)
        rec_stack.add(node)
        for neigh in id_map.get(node, []):
            if neigh not in visited:
                if dfs(neigh):
                    return True
            elif neigh in rec_stack:
                return True
        rec_stack.remove(node)
        return False

    for n in id_map:
        if n not in visited:
            if dfs(n):
                return True
    return False
# scoring commit 
