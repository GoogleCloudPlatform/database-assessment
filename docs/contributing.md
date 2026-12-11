# How to contribute

Follow these guidelines before opening a pull request.

## Before you begin

### Sign the Contributor License Agreement

Contributions require a [Contributor License Agreement](https://cla.developers.google.com/about) (CLA). You or your employer keep the copyright to your code. The CLA gives Google permission to use and redistribute your changes in this project.

If you or your employer already signed the Google CLA for another project, you do not need to sign again. Check your agreements or sign a new CLA at <https://cla.developers.google.com/>.

### Review community guidelines

This project follows [Google's Open Source Community Guidelines](https://opensource.google/conduct/).

## Contribution process

### Code reviews

All changes, including maintainer changes, require review through a GitHub pull request. See [About pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests) if you are new to GitHub pull requests.

### Testing expectations

- Run `make test-unit` and `make lint` before opening a pull request.
- Run `make docs-build` if you edited files under `docs/`.
- Add publisher tests to `tests/unit/test_publish_dma_collectors.py` using `pytest.mark.parametrize`. See [Development commands](developer_guide/commands.md) for all commands.
