from setuptools import setup

try:
    from setuptools.command.bdist_wheel import bdist_wheel
except ImportError:  # pragma: no cover
    from wheel.bdist_wheel import bdist_wheel


class PlatformWheel(bdist_wheel):
    def get_tag(self):
        return "cp312", "cp312", "linux_x86_64"


setup(cmdclass={"bdist_wheel": PlatformWheel})
