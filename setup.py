import sys
from importlib.metadata import files
from os import environ
from os.path import exists, join
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

environ['KIVY_NO_ARGS'] = '1'       # The options are for this file, not for Kivy

import kivy  # noqa: E402
from Cython.Build import cythonize  # noqa: E402
from setuptools import Extension, setup  # noqa: E402
from setuptools.command.build_py import build_py  # noqa: E402

platform = sys.platform
cstdarg = '-std=gnu99'
libraries = ['GL']
extra_compile_args = []
extra_link_args = []
global_include_dirs = []
library_dirs = []

if environ.get('NDKPLATFORM') and environ.get('LIBLINK'):
    platform = 'android'
    libraries = ['GLESv2']
elif environ.get('KIVYIOSROOT'):
    platform = 'ios'
    libraries = ['GLESv2']
    sysroot = environ.get('IOSSDKROOT', environ.get('SDKROOT'))
    global_include_dirs = [sysroot]
    extra_compile_args = ['-isysroot', sysroot]
    extra_link_args = ['-isysroot', sysroot, '-framework', 'OpenGLES']
elif platform == 'ios':
    # Python's own iOS support. Kivy brings the OpenGL functions.
    libraries = []
elif exists('/opt/vc/include/bcm_host.h'):
    platform = 'rpi'
    global_include_dirs = [
        '/opt/vc/include',
        '/opt/vc/include/interface/vcos/pthreads',
        '/opt/vc/include/interface/vmcs_host/linux',
    ]
    library_dirs = ['/opt/vc/lib']
    libraries = ['bcm_host', 'EGL', 'GLESv2']
elif exists('/usr/lib/arm-linux-gnueabihf/libMali.so'):
    platform = 'mali'
    global_include_dirs = ['/usr/include']
    library_dirs = ['/usr/lib/arm-linux-gnueabihf']
    libraries = ['GLESv2']
elif platform == 'win32':
    cstdarg = '-std=gnu99'
    libraries = ['opengl32', 'glu32', 'glew32']
    # pip builds in a folder of its own, where the compiler doesn't look
    for file in files('kivy_deps.glew_dev') or ():
        if file.name == 'glew.h':
            global_include_dirs.append(str(file.locate().resolve().parents[1]))
        elif file.name == 'glew32.lib':
            library_dirs.append(str(file.locate().resolve().parent))
elif platform.startswith('freebsd'):
    localbase = environ.get('LOCALBASE', '/usr/local')
    global_include_dirs = [join(localbase, 'include')]
    extra_link_args = ['-L', join(localbase, 'lib')]
elif platform.startswith('openbsd'):
    global_include_dirs = ['/usr/X11R6/include']
    extra_link_args = ['-L', '/usr/X11R6/lib']
elif platform == 'darwin':
    extra_compile_args = []
    extra_link_args = ['-framework', 'OpenGL', '-framework', 'ApplicationServices']
    libraries = []

do_clear_existing = True

skeleton_modules = {
    'kivent_skeleton.skeleton': ['kivent_skeleton/skeleton.pyx'],
}


def build_ext(ext_name, files):
    return Extension(
        ext_name,
        files,
        global_include_dirs + kivy.get_includes(),
        # Without the last one, the functions that old versions of Linux use
        # for -ffast-math are missing on newer ones.
        extra_compile_args=[cstdarg, '-ffast-math', '-fno-finite-math-only'] + extra_compile_args,
        libraries=libraries,
        extra_link_args=extra_link_args,
        library_dirs=library_dirs,
    )


extensions = []
skeleton_extensions = []


def build_extensions_for_modules_cython(ext_list, modules):
    ext_a = ext_list.append
    for module_name in modules:
        ext = build_ext(module_name, modules[module_name])
        if environ.get('READTHEDOCS', None) == 'True':
            ext.pyrex_directives = {'embedsignature': True}
        ext_a(ext)
    return cythonize(ext_list, compiler_directives={'language_level': '3'})


def build_extensions_for_modules(ext_list, modules):
    ext_a = ext_list.append
    for module_name in modules:
        ext = build_ext(module_name, modules[module_name])
        if environ.get('READTHEDOCS', None) == 'True':
            ext.pyrex_directives = {'embedsignature': True}
        ext_a(ext)
    return ext_list


skeleton_extensions = build_extensions_for_modules_cython(
    skeleton_extensions, skeleton_modules
)



class BuildFiles(build_py):
    """Adds the examples as a .zip. Nobody changes the files of an installed
    program, but the examples are there to be changed. places.py unpacks them
    at the first start."""

    def run(self):
        super().run()
        if self.editable_mode:
            return
        examples = Path(__file__).resolve().parent / 'examples'
        target = Path(self.build_lib, 'movent/examples.zip')
        with ZipFile(target, 'w', ZIP_DEFLATED) as packed:
            for name in 'fighter_game', 'rigby2d_fighter':
                for file in sorted((examples / name).rglob('*')):
                    if file.is_file() and '__pycache__' not in file.parts and (
                            file.name != '.DS_Store'):
                        packed.write(file, file.relative_to(examples))

    def find_package_modules(self, package, package_dir):
        """This file is not a part of Movent"""
        return [found for found in super().find_package_modules(
            package, package_dir) if found[1] != 'setup']


# The name, the version and what it needs are in pyproject.toml. The files of
# Movent are not in a folder of their own, so this says where they go.
setup(
    ext_modules=skeleton_extensions,
    packages=['movent', 'movent.widgets', 'kivent_skeleton'],
    package_dir={'movent': '.', 'movent.widgets': 'widgets',
                 'kivent_skeleton': 'kivent_skeleton'},
    package_data={'movent': ['icon/movent.png', 'sounds/*.wav'],
                  'movent.widgets': ['fonts/*'],
                  'kivent_skeleton': ['*.pxd']},
    include_package_data=False,
    cmdclass={'build_py': BuildFiles},
)
