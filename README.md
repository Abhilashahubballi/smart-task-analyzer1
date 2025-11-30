# Smart Task Analyzer - Mini Project (Django)

## Summary
This project implements the **Smart Task Analyzer**, a mini-application that scores and prioritizes tasks using a configurable algorithm. It includes a Django backend with API endpoints, a static frontend UI, unit tests, and several bonus features: dependency graph visualization with cycle detection, business-day-aware urgency calculation, an Eisenhower matrix view, a simple learning/feedback system, and unit tests for the scoring algorithm.

## How to run
1. Create & activate virtualenv:
   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```
2. Install dependencies:
   ```cmd
   pip install -r requirements.txt
   ```
3. Apply migrations:
   ```cmd
   python manage.py migrate
   ```
4. Run tests (optional):
   ```cmd
   python manage.py test
   ```
5. Start the server:
   ```cmd
   python manage.py runserver
   ```
6. Open `frontend/index.html` in your browser for the UI. Keep the Django server running so the frontend can call the API (`/api/tasks/analyze/`, `/api/tasks/suggest/`, `/api/tasks/feedback/`).

## Algorithm Explanation (≈380 words)
The scoring algorithm balances **urgency**, **importance**, **effort**, and **dependency impact** into a single numeric score (higher = higher priority). Each factor is normalized and weighted; weights are configurable and persist through a simple learning endpoint.

1. **Urgency** uses *business days until due* (weekends and a small holiday list are excluded). If a task is overdue, it receives a substantial boost: the algorithm computes an urgency factor that grows with days overdue to ensure late tasks bubble to the top. For upcoming tasks, urgency is inversely proportional to the business days remaining (tasks within a 30 business-day window are scored progressively higher). This reflects the real-world notion that a task due tomorrow deserves more attention than one due in two months, while also ignoring weekend noise.

2. **Importance** is a user-provided integer on a 1–10 scale. The algorithm normalizes this to a 0–1 range and multiplies by its weight, allowing high-impact tasks to rank well even if not imminently due.

3. **Effort** favors quick wins. Effort is transformed using the function `1 / (1 + estimated_hours)`, which yields diminishing returns for longer tasks. This encourages short tasks to be scheduled earlier when other factors are similar.

4. **Dependencies**: Tasks that *block* other tasks receive a bonus proportional to how many tasks depend on them. The system inspects the provided task list, counts occurrences where a task is referenced in others' dependencies, and rewards tasks that unblock work. Conversely, tasks that depend on many other tasks get a small penalty via positioning within the dependency graph (they naturally appear later).

Scores are computed as:
```
score = urgency_factor*100*W_urgency + importance_norm*100*W_importance + effort_score*100*W_effort + dep_bonus*100*W_dependency
```
Where `W_*` are configurable weights (default: urgency 0.5, importance 0.3, effort 0.1, dependency 0.1). The system supports runtime feedback through `/api/tasks/feedback/` which can update weights; this allows personalization or a simple learning loop.

Edge cases handled:
- Missing/invalid due dates are treated as far-future (low urgency).
- Missing numeric fields default to safe values (importance=5, estimated_hours=1).
- Circular dependencies are detected using DFS; when present, the API returns `meta.has_cycle = true` and the frontend highlights edges.

## Design Decisions & Trade-offs
- **Business-day urgency** avoids weekend/holiday noise but keeps implementation simple by using a short holiday list; a production system would use a regional holiday API.
- **Quick-win bias**: favoring low-effort tasks improves perceived productivity but can deprioritize long high-value tasks; weights are configurable to tune that trade-off.
- **Dependency handling** is lightweight (counts blocking occurrences) rather than computing critical paths — keeps complexity low and meets assignment goals.

## Time Breakdown (approx)
- Project setup & scaffolding: 20 mins
- Algorithm design & implementation: 50 mins
- Frontend UI & dependency graph: 40 mins
- Bonus features (matrix, date intelligence, learning): 40 mins
- Tests, README, packaging: 30 mins

## Bonus Challenges Implemented
- Dependency Graph Visualization with cycle detection (client-side SVG layout)
- Date Intelligence (weekend & small holiday list)
- Eisenhower Matrix view (2x2 grid)
- Learning System: `/api/tasks/feedback/` to persist updated weights
- Unit tests for scoring and cycle detection

## Future Improvements
- Replace the custom SVG layout with a full graph library (Dagre/D3) for interactive panning/zooming and better layouts.
- Expand holiday configuration per user locale.
- Implement authentication and saved projects.
- Add persistent task storage endpoints (create/read/update/delete) and full frontend integration.
- Add comprehensive CI and linting.

## Files of interest
- `tasks/scoring.py` — scoring logic and cycle detection
- `tasks/views.py` — API endpoints (`analyze`, `suggest`, `feedback`)
- `frontend/script.js` — improved dependency graph and UI integration
- `tasks/tests.py` — unit tests

---