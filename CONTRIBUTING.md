# Contributing

## Prerequisites and running the project

Install Python 3.13 and the project dependencies:

```text
python -m pip install -r requirements.txt
```

The CI workflow tests with Python 3.13.

Run the game from the repository root:

```text
python main.py
```

Run the project tests with:

```text
python -m unittest discover -s tests
```

## Project workflow and scope

Keep contributions small and preserve the central joke: the puzzle ultimately
means “Test tested testing Test,” involving two people named Test.

Use **Dev Chat** to discuss requirements and approve gameplay scope. Use
**VS Code Copilot Chat** to inspect, implement, and test the approved work.
Develop gameplay in small checkpoints; do not begin a later checkpoint before
Dev Chat has reviewed the previous one.

## Reporting bugs and suggesting gameplay changes

Use the **Bug report** issue form for reproducible problems. Include the steps
to reproduce the issue and your Python version.

Use the **Feature or gameplay suggestion** issue form to propose changes. Explain
the intended player experience, then discuss gameplay scope in Dev Chat before
implementation.

## License

This project is distributed under the [MIT License](LICENSE).
