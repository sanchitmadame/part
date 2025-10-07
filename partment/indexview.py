from django.http import HttpResponse

def index(request):
    html = """
    <html>
    <head>
        <title>Partment Dev Home</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            h1 { color: #2c3e50; }
            ul { list-style: none; padding: 0; }
            li { margin: 10px 0; }
            a { color: #2980b9; text-decoration: none; font-size: 1.2em; }
            a:hover { text-decoration: underline; }
        </style>
    </head>
    <body>
        <h1>Welcome to Partment Dev Environment</h1>
        <ul>
            <li><a href="/admin/" target="_blank">Django Admin</a></li>
            <li><a href="http://localhost:8025" target="_blank">MailHog (Email Testing)</a></li>
            <li><a href="http://localhost:5050" target="_blank">pgAdmin (DB GUI)</a></li>
            <li><a href="http://localhost:5555" target="_blank">Flower (Celery Monitoring)</a></li>
            <li><a href="/swagger/" target="_blank">Swagger API Docs</a></li>
            <li><a href="/redoc/" target="_blank">ReDoc API Docs</a></li>
            <li><a href="http://localhost:8081" target="_blank">Redis Commander (Redis GUI)</a></li>
        </ul>
        <p>Update <code>partment/indexview.py</code> to add more links!</p>
    </body>
    </html>
    """
    return HttpResponse(html)