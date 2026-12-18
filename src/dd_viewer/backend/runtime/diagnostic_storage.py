"""I12 in-memory bounded diagnostics. No log files or sensitive inputs."""
class SessionDiagnosticStorage:
    def __init__(self):
        self.logs=[]
        self.issues={}
        self.tasks={}
        self.issue_overflow=False
        self.log_truncated=False
