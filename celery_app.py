from celery import Celery

# cria instancia do celery
celery_app = Celery(
    "tarefas_livros",
    broker = "redis://redis:6379/0",
    backend = "redis://redis:6379/0"
)

#configurações do celery
celery_app.conf.update(
    task_track_started = True,
    result_expires = 3600,
    result_persistent= True,
    task_serializer = "json",
    accept_content = ["json"]
)