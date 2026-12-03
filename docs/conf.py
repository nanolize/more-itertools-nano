import os
import sys

# Sphinx runs this file with the docs directory as the working directory.
sys.path.insert(0, os.path.abspath('..'))

import more_itertools

build_dir = '_build'
rtd_path = 'https://more-itertools.readthedocs.io/en/stable/'
table_width = 200

# README.pprst is the README the docs include: table links made relative, rows re-padded to one width.
with open('../README.rst') as source:
    readme = source.readlines()
os.makedirs(build_dir, exist_ok=True)
with open(os.path.join(build_dir, 'README.pprst'), 'w') as target:
    target.writelines(
        row.replace(rtd_path, '').rstrip(' |\n').ljust(table_width - 1) + '|\n'
        if row.startswith('|') and row.endswith('|\n')
        else row
        for row in readme
    )

project = 'more-itertools'
copyright = '2012, Erik Rose'
version = release = more_itertools.__version__

extensions = ['sphinx.ext.autodoc', 'sphinx.ext.viewcode']
templates_path = ['_templates']
source_suffix = '.rst'
master_doc = 'toctree'
exclude_patterns = [build_dir]
pygments_style = 'sphinx'
pygments_dark_style = 'monokai'

html_theme = 'furo'
html_static_path = ['_static']
html_css_files = ['_static/theme_overrides.css']
htmlhelp_basename = 'more-itertoolsdoc'

latex_elements = {}
latex_documents = [
    ('index', 'more-itertools.tex', 'more-itertools Documentation', 'Erik Rose', 'manual')
]
man_pages = [
    ('index', 'more-itertools', 'more-itertools Documentation', ['Erik Rose'], 1)
]
texinfo_documents = [
    (
        'index',
        'more-itertools',
        'more-itertools Documentation',
        'Erik Rose',
        'more-itertools',
        'One line description of project.',
        'Miscellaneous',
    )
]
