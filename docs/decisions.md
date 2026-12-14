# Decisions

1. I used rules instead of a language model for extraction because each template has a fixed wording and rules are easy to explain in an interview. The trade-off is that a new template needs new labels.
2. I kept the checker separate from the solver so a bug in the model cannot hide a bad schedule. The trade-off is duplicate duration logic.
3. I fall back to EDD when CP-SAT returns a schedule that fails the checker. The trade-off is a worse plan instead of no plan.
4. I split training and test rows by order id so one order never appears on both sides. In my generated history every row has its own order id, so here it behaves like a random split; it matters on data where one order has several rows. The trade-off is fewer independent rows than a row-based split.
5. I use synthetic data because no real factory data was available. The trade-off is that the numbers describe the generator, not a real plant.
6. I use SQLite locally and PostgreSQL in Docker because SQLite is simple to start and PostgreSQL matches deployment. The trade-off is two connection setups.
7. The solver supports frozen operations (already-started work stays where it is) and a not-before time, and the stress test uses both. The Disruptions page currently re-plans every job; sending the frozen operations from the API is the next step. The trade-off is a simpler API now.
8. I store the whole schedule response as JSON on the run row so history stays readable. The trade-off is that queries inside a schedule need Python.
9. I added the optional language model only for `/ask`, with a passage fallback, so the app works with no key. The trade-off is that answers are only as good as the local documents.
10. I draw the Gantt with plain SVG and no chart library because the frontend stack is deliberately small. The trade-off is that I wrote the axis and tooltips myself.
