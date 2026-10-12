def pytest_configure(config):
    config.addinivalue_line("markers", "live: hits real arXiv, HF Papers and GitHub; runs only with LASSE_LIVE=1")
