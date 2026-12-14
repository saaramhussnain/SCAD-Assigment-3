import random
from locust import HttpUser, task, between

class Student(HttpUser):
    wait_time = between(1, 2)      # a student re-tries / clicks every 1-2 s at 8:00 am
    endpoint = "/v1/bookings"      # overridden per run with:  --class-picker or env var

    @task
    def book(self):
        self.client.post(self.endpoint, name=self.endpoint,
                         json={"student_id": random.randint(1, 600),
                               "seat_id": random.randint(1, 300)})

class V1(Student):
    endpoint = "/v1/bookings"

class V2(Student):
    endpoint = "/v2/bookings"
