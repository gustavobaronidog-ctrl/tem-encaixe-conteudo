import ig, subprocess
print("expira em (s):", ig.renovar_token())
subprocess.run(["git", "add", "token.enc"], check=True)
subprocess.run(["git", "commit", "-m", "renova token"], check=True)
subprocess.run(["git", "pull", "--rebase", "-q"]); subprocess.run(["git", "push", "-q"], check=True)
