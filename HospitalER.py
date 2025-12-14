import simpy
import random
import statistics
import matplotlib.pyplot as plt

# GLOBAL DEFAULT PARAMETERS
RANDOM_SEED = 42
DEFAULT_ARRIVAL_RATE = 7             # average time between patient arrivals
DEFAULT_DOCTOR_SERVICE_TIME = 25     # average treatment time
DEFAULT_NURSE_SERVICE_TIME = 5       # average treatment time or triage evaluation 
DEFAULT_NUM_DOCTORS = 4
DEFAULT_NUM_NURSES = 6
DEFAULT_SIM_TIME = 1440

# Priority levels
PRIORITY_TYPES = {
    "Immediate": 1,
    "Emergency": 2,
    "Urgent": 3,
    "Semi Urgent": 4
}

# -----------------------------
''' Patient Process
arrival -> waiting -> treatment -> departure '''
# -----------------------------
def patient(env, name, doctors, nurses,
            doctor_service_time, nurse_service_time,
            wait_times, doctor_busy_ref, nurse_busy_ref):

    priority_type = random.choices(list(PRIORITY_TYPES.keys()), weights=[1, 2, 4, 8])[0]
    priority = PRIORITY_TYPES[priority_type]
    arrival_time = env.now

    # ---- Nurse first (triage / minor treatment) ----
    with nurses.request() as nurse_req:
        yield nurse_req
        nurse_start = env.now
        yield env.timeout(random.expovariate(1.0 / nurse_service_time))
        nurse_busy_ref[0] += env.now - nurse_start

    # Semi-urgent cases may finish with nurse only
    if priority_type == "Semi Urgent" and random.random() < 0.7:
        wait_times[priority_type].append(env.now - arrival_time)
        return

    # Doctor treatment
    with doctors.request(priority=priority) as doc_req:
        yield doc_req

        wait = env.now - arrival_time
        wait_times[priority_type].append(wait)
        
        doc_start = env.now
        yield env.timeout(random.expovariate(1.0 / doctor_service_time))
        doctor_busy_ref[0] += env.now - doc_start


# -----------------------------
''' Patient Arrival Generator
Continuously creates new patient processes '''
# -----------------------------
def patient_arrival(env, doctors, nurses, arrival_rate,
                    doctor_service_time, nurse_service_time,
                    wait_times, doctor_busy_ref, nurse_busy_ref):
    i = 0
    while True:
        yield env.timeout(random.expovariate(1.0 / arrival_rate))
        i += 1
        env.process(patient(env, f"Patient {i}", doctors, nurses, doctor_service_time, nurse_service_time, wait_times, doctor_busy_ref, nurse_busy_ref))


# -----------------------------
# RUN SIMULATION
# -----------------------------
def run_simulation(num_doctors, num_nurses, arrival_rate, sim_time):

    random.seed(RANDOM_SEED)
    env = simpy.Environment()

    doctors = simpy.PriorityResource(env, capacity=num_doctors)
    nurses = simpy.Resource(env, capacity=num_nurses)

    wait_times = {k: [] for k in PRIORITY_TYPES}
    doctor_busy_ref = [0]
    nurse_busy_ref = [0]

    # Start processes
    env.process(
        patient_arrival(env, doctors, nurses,
                        arrival_rate,
                        DEFAULT_DOCTOR_SERVICE_TIME,
                        DEFAULT_NURSE_SERVICE_TIME,
                        wait_times,
                        doctor_busy_ref,
                        nurse_busy_ref)
    )

    env.run(until=sim_time)

    # Compute results
    avg_waits = {k: (statistics.mean(v) if v else 0)
                 for k, v in wait_times.items()}

    doctor_util = doctor_busy_ref[0] / (num_doctors * sim_time) * 100
    nurse_util = nurse_busy_ref[0] / (num_nurses * sim_time) * 100
    total_patients = sum(len(times) for times in wait_times.values())

    return avg_waits, doctor_util, nurse_util, total_patients


# -----------------------------
''' INTERACTIVE SIMULATION
 Prompt user for parameters, run the simulation, and show results + charts.'''
# -----------------------------
def interactive_simulation():
    print("Hospital ER Simulation")
    print("Press Enter to use defaults\n")
    
    # User inputs
    try:
        num_doctors = int(input(f"Doctors [default={DEFAULT_NUM_DOCTORS}]: ") or DEFAULT_NUM_DOCTORS)
        num_nurses = int(input(f"Nurses [default={DEFAULT_NUM_NURSES}]: ") or DEFAULT_NUM_NURSES)
        arrival_rate = float(input(f"Arrival interval [default={DEFAULT_ARRIVAL_RATE}]: ") or DEFAULT_ARRIVAL_RATE)
        sim_time = int(input(f"Simulation time [default={DEFAULT_SIM_TIME}]: ") or DEFAULT_SIM_TIME)
    except ValueError:
        print("Invalid input, using defaults.")
        num_doctors = DEFAULT_NUM_DOCTORS
        num_nurses = DEFAULT_NUM_NURSES
        arrival_rate = DEFAULT_ARRIVAL_RATE
        sim_time = DEFAULT_SIM_TIME

    # Run simulation
    avg_waits, doc_util, nurse_util, total_patients = run_simulation(num_doctors, num_nurses, arrival_rate, sim_time)

    # Display results
    print("\n=== Results ===")
    for k, v in avg_waits.items():
        print(f"{k} avg wait: {v:.2f} min")
    print(f"Doctor utilization: {doc_util:.2f}%")
    print(f"Nurse utilization: {nurse_util:.2f}%")
    print(f"Total patients treated: {total_patients}")

    visualize_results(avg_waits)


# -----------------------------
''' VISUALIZATION
Generate visualizations for waiting times and utilization.
Bar char - average waiting times'''
# -----------------------------
def visualize_results(avg_waits):
    plt.figure(figsize=(8, 5))
    plt.bar(avg_waits.keys(), avg_waits.values(), color=['red', 'orange', 'yellow', 'green'])
    plt.title("Average Waiting Time by Patient Category")
    plt.xlabel("Patient Type")
    plt.ylabel("Average Wait (minutes)")
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.show()

# -----------------------------
# SCENARIO COMPARISON
# -----------------------------
def scenario_analysis(priority_type, arrival_rate_plot=DEFAULT_ARRIVAL_RATE):
    """Run multiple simulations for different numbers of doctors and compare results."""
    scenarios = [2, 4, 6, 8, 10]
    avg_waits_all = []

    for d in scenarios:
        avg_waits, _, _, _ = run_simulation(num_doctors=d,
                                         num_nurses=DEFAULT_NUM_NURSES,
                                         arrival_rate=arrival_rate_plot,
                                         sim_time=DEFAULT_SIM_TIME)
        avg_waits_all.append(avg_waits[priority_type])

    # Plot comparison
    plt.plot(scenarios, avg_waits_all, marker='o', color='purple')
    plt.title(f"Effect of Number of Doctors on {priority_type} Case Wait Times")
    plt.xlabel("Number of Doctors")
    plt.ylabel("Average Wait (minutes)")
    plt.grid(True)
    plt.show()
    
# -----------------------------
# RUN
# -----------------------------
interactive_simulation()
# scenario comparison
# scenario_analysis("Immediate")
# scenario_analysis("Emergency")
# scenario_analysis("Urgent")
# scenario_analysis("Semi Urgent")
# scenario_analysis("Critical",10)
