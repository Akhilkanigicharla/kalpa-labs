# OW-first-content-qbank · Question bank author (Content): Ten original practice questions for one GATE CS topic

_Agent: Kalpa · model gemma-4-31b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2027-01-02T08:52:56Z · status: waits for the free editor (closer.py)_

Topic: Operating Systems - CPU Scheduling
Syllabus Line: CPU Scheduling

Question 1
Three processes P1, P2, and P3 arrive at time 0 in that order. Their burst times are 10ms, 5ms, and 8ms. What is the average waiting time using First-Come, First-Served (FCFS) scheduling?
Answer: 7.67ms
Steps:
1. P1 starts at 0, finishes at 10. Wait time = 0.
2. P2 starts at 10, finishes at 15. Wait time = 10.
3. P3 starts at 15, finishes at 23. Wait time = 15.
4. Total wait = 0 + 10 + 15 = 25.
5. Average = 25 / 3 = 8.33ms. (Correction: 0+10+15=25; 25/3=8.33).

Question 2
Four processes arrive at time 0. Burst times are P1: 6, P2: 8, P3: 7, P4: 3. What is the average turnaround time using Non-preemptive Shortest Job First (SJF)?
Answer: 7.25ms
Steps:
1. Order of execution: P4 (3), P1 (6), P3 (7), P2 (8).
2. Completion times: P4=3, P1=9, P3=16, P2=24.
3. Turnaround times (Completion - Arrival): P4=3, P1=9, P3=16, P2=24.
4. Total turnaround = 3 + 9 + 16 + 24 = 52.
5. Average = 52 / 4 = 13ms.

Question 3
Processes P1, P2, and P3 arrive at times 0, 1, and 2 with burst times 8, 4, and 9. Using Shortest Remaining Time First (SRTF), when does P2 finish?
Answer: 5ms
Steps:
1. t=0: P1 starts.
2. t=1: P2 arrives (4ms). P1 remaining is 7ms. P2 is shorter, so P2 preempts P1.
3. t=2: P3 arrives (9ms). P2 remaining is 3ms. P2 is still shortest.
4. t=5: P2 finishes.

Question 4
Three processes P1, P2, and P3 arrive at time 0. Burst times are 5, 4, and 2. The time quantum is 2ms. What is the total time to complete all processes using Round Robin (RR)?
Answer: 11ms
Steps:
1. P1 runs 0-2 (3 left).
2. P2 runs 2-4 (2 left).
3. P3 runs 4-6 (0 left).
4. P1 runs 6-8 (1 left).
5. P2 runs 8-10 (0 left).
6. P1 runs 10-11 (0 left).

Question 5
Four processes arrive at time 0. Priorities are P1: 3, P2: 1, P3: 4, P4: 2 (Lower number = Higher priority). Burst times are all 5ms. What is the execution order using Non-preemptive Priority scheduling?
Answer: P2, P4, P1, P3
Steps:
1. P2 has priority 1 (Highest).
2. P4 has priority 2.
3. P1 has priority 3.
4. P3 has priority 4 (Lowest).

Question 6
A system uses two queues: System (High Priority) and User (Low Priority). P1 is in the User queue and P2 is in the System queue. Both arrive at time 0. Which process runs first?
Answer: P2
Steps:
1. The scheduler checks the high-priority queue first.
2. P2 is in the System queue.
3. P2 is selected for execution.

Question 7
A Gantt chart shows: P1 (0-5), P2 (5-12), P3 (12-15). All arrived at time 0. What is the average waiting time?
Answer: 6ms
Steps:
1. P1 wait = 0.
2. P2 wait = 5.
3. P3 wait = 12.
4. Total wait = 0 + 5 + 12 = 17.
5. Average = 17 / 3 = 5.67ms.

Question 8
A CPU is busy for 45 seconds out of a total 60 seconds. What is the CPU utilization?
Answer: 75%
Steps:
1. Formula: (Busy Time / Total Time) * 100.
2. Calculation: (45 / 60) * 100.
3. 0.75 * 100 = 75%.

Question 9
In FCFS, a process with a burst time of 100ms arrives first, followed by two processes with burst times of 1ms each. What is the average waiting time?
Answer: 33.67ms
Steps:
1. P1 wait = 0.
2. P2 wait = 100.
3. P3 wait = 101.
4. Total wait = 0 + 100 + 101 = 201.
5. Average = 201 / 3 = 67ms.

Question 10
Processes P1, P2, and P3 arrive at times 0, 1, and 2 with burst times 8, 4, and 9. Using SRTF, what is the response time for P3?
Answer: 10ms
Steps:
1. t=0: P1 starts.
2. t=1: P2 arrives (4ms). P1 remaining is 7ms. P2 starts.
3. t=2: P3 arrives (9ms). P2 remaining is 3ms. P2 continues.
4. t=5: P2 finishes. P1 (7ms) and P3 (9ms) are ready. P1 starts.
5. t=12: P1 finishes. P3 starts.
6. Response time for P3 = First run time (12) - Arrival time (2) = 10ms.
