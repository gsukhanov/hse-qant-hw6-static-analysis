import os
import time
import socket
import pytest
from subprocess import Popen, PIPE
from pathlib import Path
from random import randint
from urllib.error import URLError
from urllib.request import urlopen

from ru.hse.client.Client import Client


def _wait_port(host: str, port: int, timeout_s: float = 10.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"Server did not start on {host}:{port} within {timeout_s}s")


def _wait_http_ready(url: str, timeout_s: float = 20.0) -> None:
    """Ждёт, пока Javalin зарегистрирует маршруты, а не только откроет порт."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urlopen(url, timeout=0.5) as response:
                if response.status == 200:
                    return
        except (URLError, OSError):
            pass
        time.sleep(0.1)
    raise RuntimeError(f"HTTP endpoint {url} did not become ready within {timeout_s}s")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"

        java_home = os.getenv("JAVA_HOME")
        if java_home:
            java_executable = str(
                Path(java_home) / "bin" / ("java.exe" if os.name == "nt" else "java")
            )
        else:
            java_executable = "java"

        # Берём свободный порт: фиксированный 7000 может быть занят на CI-раннере.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = int(probe.getsockname()[1])

        process = Popen(
            [java_executable, "-jar", jar_path.name, str(port)],
            cwd=str(server_dir),
            stdin=PIPE,
            stdout=PIPE,
            stderr=PIPE,
            text=True,
        )

        try:
            _wait_port("127.0.0.1", port, timeout_s=20)
            _wait_http_ready(f"http://127.0.0.1:{port}/")
        except RuntimeError:
            process.kill()
            raise

        os.environ["SERVER_URL"] = f"http://127.0.0.1:{port}"
        yield "local-server"
        os.environ.pop("SERVER_URL", None)

        stdout = ""
        stderr = ""
        try:
            stdout, stderr = process.communicate(input="stop\n", timeout=10)
        except Exception:
            try:
                process.kill()
            except Exception:
                pass
            try:
                stdout, stderr = process.communicate(timeout=5)
            except Exception:
                pass

        # Вывод сервера полезен для диагностики интеграционных сбоев в CI.
        print("--- Java server stdout (tail) ---")
        print(stdout[-4000:])
        print("--- Java server stderr (tail) ---")
        print(stderr[-4000:])

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        #arrange
        rand_value = randint(0, 2000)
        login = f"loginRegisterCorrect_{rand_value}"

        #act
        account = self.client.register(login, "somePassword")

        #assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_client_login_success(self):
        #arrange
        rand_value = randint(0, 2000)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        #act
        account = self.client.login(login, "somePassword")

        #assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)