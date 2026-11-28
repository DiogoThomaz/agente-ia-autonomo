import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.hermes import hermes_delegate_task


class HermesDelegateTaskTests(unittest.TestCase):
    @patch("src.hermes.subprocess.Popen")
    @patch("src.hermes.shutil.which", return_value="/home/diogo/.local/bin/hermes")
    def test_delegates_to_hermes_chat_with_gpt_terra_and_streams_output(self, mock_which, mock_popen):
        process = mock_popen.return_value
        process.stdin = unittest.mock.Mock()
        process.stdout = io.StringIO("linha 1\nlinha 2\n")
        process.returncode = 0
        process.poll.return_value = 0
        process.wait.return_value = 0

        with tempfile.TemporaryDirectory() as directory, patch("builtins.print") as mock_print:
            workdir = Path(directory)
            self.assertTrue(
                hermes_delegate_task(
                    "Execute os testes E2E",
                    workdir=workdir,
                    model="gpt-5.6-terra",
                    timeout=42,
                )
            )

            command = mock_popen.call_args.args[0]
            self.assertEqual(
                command,
                [
                    "/home/diogo/.local/bin/hermes",
                    "chat",
                    "--query-file",
                    "-",
                    "--oneshot",
                    "--quiet",
                    "--yolo",
                    "--model",
                    "gpt-5.6-terra",
                    "--in",
                    str(workdir),
                ],
            )
            self.assertEqual(mock_popen.call_args.kwargs["stdin"], -1)
            self.assertEqual(mock_popen.call_args.kwargs["stdout"], -1)
            self.assertEqual(mock_popen.call_args.kwargs["stderr"], -2)
            process.stdin.write.assert_called_once_with("Execute os testes E2E")
            process.stdin.close.assert_called_once_with()
            mock_print.assert_any_call("linha 1\n", end="", flush=True)
            mock_print.assert_any_call("linha 2\n", end="", flush=True)

    @patch("src.hermes.shutil.which", return_value=None)
    def test_returns_false_when_hermes_is_not_installed(self, mock_which):
        with tempfile.TemporaryDirectory() as directory:
            self.assertFalse(hermes_delegate_task("teste", workdir=Path(directory)))


if __name__ == "__main__":
    unittest.main()
