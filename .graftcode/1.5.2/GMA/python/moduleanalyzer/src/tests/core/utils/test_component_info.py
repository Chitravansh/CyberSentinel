from importlib.metadata import version

from moduleanalyzer.src.core.utils.component_info import ComponentInfo


class TestAnalyzerPackageVersion:
    def test_get_analyzer_package_version_matches_installed_distribution(self):
        expected = version("graftcodemoduleanalyzer")
        assert ComponentInfo.get_analyzer_package_version() == expected
        assert ComponentInfo.GMA_UGM_VERSION == expected
        assert ComponentInfo.GMA_UGM_VERSION != "1.0.0"

    def test_get_analyzer_package_version_matches_gma_ugm_version_constant(self):
        assert (
            ComponentInfo.get_analyzer_package_version()
            == ComponentInfo.GMA_UGM_VERSION
        )
