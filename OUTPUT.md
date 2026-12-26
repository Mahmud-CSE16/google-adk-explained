# Run log: the real output of every demo

Run 2026-12-26 on Python 3.12.11, google-adk 2.11.0, google-genai 2.34.0 (Darwin arm64).
No model is called anywhere: `_scripted.py` is a real `BaseLlm` subclass that replays scripted turns, so the
Runner, events, sessions, state, tools, callbacks and workflow agents are all real ADK. Timings in `04` vary by a
few hundredths of a second between runs; the order and the overlap do not.

Re-run: `python3 run_all.py` (uses `uv run --with google-adk==2.11.0`).

## 01_first_agent.py

```text
trip_desk    call get_weather(city='Lisbon')
trip_desk    result get_weather -> {'city': 'Lisbon', 'forecast': 'sunny', 'high_c': 24}
trip_desk    text 'Lisbon looks great: sunny, 24°C. Pack light.'
events stored in the session: 4 | authors: ['user', 'trip_desk', 'trip_desk', 'trip_desk']
schema the model sees: {'name': 'get_weather', 'parameters_json_schema': {'properties': {'city': {'title': 'City', 'type': 'string'}}, 'required': ['city'], 'title': 'get_weatherParams', 'type': 'object'}}
description: Returns today's forecast for a city.
```

## 02_state_scopes.py

```text
trip_desk    call remember_trip(city='Lisbon')
trip_desk    result remember_trip -> {'saved': True} | state_delta={'city': 'Lisbon', 'user:diet': 'vegetarian', 'app:currency': 'EUR'}
trip_desk    text 'Saved.'
priya, same session : {'city': 'Lisbon', 'app:currency': 'EUR', 'user:diet': 'vegetarian'}
priya, new session  : {'app:currency': 'EUR', 'user:diet': 'vegetarian'}
kenji, new session  : {'app:currency': 'EUR'}
```

## 03_sequential_output_key.py

```text
scout        text 'Hotel Alfama, $140/night, 0.4 km from venue' | state_delta={'hotel': 'Hotel Alfama, $140/night, 0.4 km from venue'}
writer       text 'Day 1: check in at Hotel Alfama ($140/night). Walk 5 min to the venue.'
state after: {'hotel': 'Hotel Alfama, $140/night, 0.4 km from venue', 'user:diet': 'vegetarian'}
writer's instruction as sent: Write day 1 of the itinerary. Hotel: Hotel Alfama, $140/night, 0.4 km from venue. Diet: vegetarian
```

## 04_parallel_fanout.py

```text
flights_scout [fan_out.flights_scout] call search(kind='flights', seconds=0.6)
hotels_scout [fan_out.hotels_scout] call search(kind='hotels', seconds=0.2)
weather_scout [fan_out.weather_scout] call search(kind='weather', seconds=0.4)
hotels_scout [fan_out.hotels_scout] result search -> {'kind': 'hotels', 'done_at_s': 0.4}
hotels_scout [fan_out.hotels_scout] text 'Hotel Alfama, $140/night' | state_delta={'hotels': 'Hotel Alfama, $140/night'}
weather_scout [fan_out.weather_scout] result search -> {'kind': 'weather', 'done_at_s': 0.6}
weather_scout [fan_out.weather_scout] text 'Sunny, 24°C' | state_delta={'weather': 'Sunny, 24°C'}
flights_scout [fan_out.flights_scout] result search -> {'kind': 'flights', 'done_at_s': 0.8}
flights_scout [fan_out.flights_scout] text 'TAP 6 seats, $310 each' | state_delta={'flights': 'TAP 6 seats, $310 each'}
merger       text 'Plan ready: flights, hotel and weather in.'
total wall time: 0.8s (the waits add up to 1.2s)
```

## 05_loop_critic.py

```text
writer       text 'Draft 1: 4-star hotel, total $5,600' | state_delta={'draft': 'Draft 1: 4-star hotel, total $5,600'}
critic       text 'Over by $600. Swap to a 3-star hotel.' | state_delta={'critique': 'Over by $600. Swap to a 3-star hotel.'}
writer       text 'Draft 2: 3-star hotel, total $4,700' | state_delta={'draft': 'Draft 2: 3-star hotel, total $4,700'}
critic       call exit_loop()
critic       result exit_loop -> {'result': None} | escalate=True
final draft: Draft 2: 3-star hotel, total $4,700
```

## 06_transfer_vs_agenttool.py

```text
A) transfer (sub_agents)
  coordinator  call transfer_to_agent(agent_name='visa_expert')
  coordinator  result transfer_to_agent -> {'result': None} | transfer_to_agent='visa_expert'
  visa_expert  text 'Kenji needs no visa for 90 days.'
B) AgentTool
  coordinator  call visa_expert(request='Does a Japanese citizen need a visa?')
  coordinator  result visa_expert -> {'result': 'No visa for stays up to 90 days.'}
  coordinator  text 'Good news: Kenji can travel visa-free. Booking continues.'
```

## 07_callbacks_guardrail.py

```text
> My card is 4111 1111 1111 1111, book anything
  trip_desk    text "Please don't paste card numbers here."
> Book Palácio Luxe
  trip_desk    call book_hotel(name='Palácio Luxe', total_usd=6200)
  trip_desk    result book_hotel -> {'error': 'Blocked: $6200 is over the $5000 budget.'}
  trip_desk    text "That hotel is over budget, so I didn't book it."
model calls made: 2 | hotels actually booked: []
```

## 08_memory_artifacts.py

```text
trip_desk    text 'Noted: the whole team eats vegetarian.'
trip_desk    call save_itinerary(text='# Lisbon v1')
trip_desk    result save_itinerary -> {'saved_version': 0} | artifact_delta={'itinerary.md': 0}
trip_desk    text 'Saved.'
trip_desk    call save_itinerary(text='# Lisbon v2, 3-star hotel')
trip_desk    result save_itinerary -> {'saved_version': 1} | artifact_delta={'itinerary.md': 1}
trip_desk    text 'Updated.'
versions of itinerary.md: [0, 1]
latest: # Lisbon v2, 3-star hotel
a month later, search 'vegetarian': ["We're all vegetarian.", 'Noted: the whole team eats vegetarian.']
```

## 09_confirmation_hitl.py

```text
trip_desk    call pay_deposit(amount_usd=840)
trip_desk    call adk_request_confirmation(originalFunctionCall={'id': 'adk-0efa0fcb-53f5-4e5c-a602-b7a136faf6ad', 'args': {'amount_usd': 840}, 'name': 'pay_deposit'}, toolConfirmation={'hint': 'Please approve or reject the tool call pay_deposit() by responding with a FunctionResponse with an expected ToolConfirmation payload.', 'confirmed': False})
trip_desk    result pay_deposit -> {'error': 'This tool call requires confirmation, please approve or reject.'}
-- run paused. charged so far: []. Priya taps Approve --
trip_desk    result pay_deposit -> {'paid': 840}
trip_desk    text 'Deposit paid: $840.'
charged: [840]
```

## 10_pitfalls.py

```text
1) direct write  -> {'budget_usd': 5000}
   via an event -> {'budget_usd': 4500}
2) both wrote 'hotel'; it now holds: 'Hotel Alfama, $140' (the slower scout's answer)
3) stopped after 5 model calls: LlmCallsLimitExceededError
   default cap: 500
```

## 11_graph_workflow.py

```text
trip_router@1/classify@1       CHANGE
trip_router@1/router@1         route='CHANGE'
trip_router@1/change_booking@1 Opening the existing booking to change dates...
```

## 12_persistence.py

```text
process 1, in-memory: wrote {'hotel': 'Hotel Alfama', 'user:diet': 'vegetarian'}
process 1, sqlite   : wrote {'hotel': 'Hotel Alfama', 'user:diet': 'vegetarian'}
process 2, in-memory: session not found
process 2, sqlite   : found 1 event(s), state {'hotel': 'Hotel Alfama', 'user:diet': 'vegetarian'}
```

## 13_workflow_fanout_join.py

```text
merge received keys: ['flights_scout', 'hotels_scout', 'weather_scout']
  hotels_scout   done at 0.2s
  weather_scout  done at 0.4s
  flights_scout  done at 0.6s
final: Plan ready: flights, hotel and weather in.
total wall time: 0.6s (the waits add up to 1.2s) · model calls: 0
```

## 14_workflow_loop.py

```text
refine@1/writer@1          Draft 1: 4-star hotel, total $5,600
refine@1/budget_check@1    route='REVISE' 
refine@1/writer@2          Draft 2: 3-star hotel, total $4,700
refine@1/budget_check@2    route='DONE' 
refine@1/finish@1          Approved: Draft 2: 3-star hotel, total $4,700
totals checked: [5600, 4700]
```

## 15_trip_desk_graph.py

```text
trip_desk@1/classify@1                       PLAN
trip_desk@1/router@1                         route='PLAN'
trip_desk@1/plan_trip@1/writer@1             Draft 1: 4-star hotel, total $5,600
trip_desk@1/plan_trip@1/budget_check@1       route='REVISE'
trip_desk@1/plan_trip@1/writer@2             Draft 2: 3-star hotel, total $4,700
trip_desk@1/plan_trip@1/budget_check@2       route='DONE'
trip_desk@1/plan_trip@1/approve@1            PAUSED: Draft 2: 3-star hotel, total $4,700. Approve the $840 hotel deposit?
-- run paused. booked so far: []. Priya taps Approve --
trip_desk@1/plan_trip@1/book@1               Booked. Priya said: Approve
booked: [840] | model calls: 3
```

## 16_deprecations.py

```text
SequentialAgent  SequentialAgent is deprecated in favor of Workflow and will be removed in a future version. Workflow cannot yet be used as an LlmAgent sub-agent.
ParallelAgent    ParallelAgent is deprecated in favor of Workflow and will be removed in a future version. Workflow cannot yet be used as an LlmAgent sub-agent.
LoopAgent        LoopAgent is deprecated in favor of Workflow and will be removed in a future version. Workflow cannot yet be used as an LlmAgent sub-agent.
```

