from rq import Worker

from task_queue import get_queue


def run_worker() -> None:
    queue = get_queue()
    worker = Worker([queue], connection=queue.connection)
    worker.work()


if __name__ == "__main__":
    run_worker()
