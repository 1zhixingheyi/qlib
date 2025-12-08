.. _installation:

============
安装指南
============

.. currentmodule:: qlib


``Qlib`` 安装
=====================
.. note::

   `Qlib` 支持 `Windows` 和 `Linux`。推荐在 `Linux` 环境下使用 `Qlib`。``Qlib`` 支持 Python3，最高支持到 Python3.8。

用户可以通过以下命令使用 pip 轻松安装 ``Qlib``：

.. code-block:: bash

   pip install pyqlib


此外，用户可以通过以下步骤从源代码安装 ``Qlib``：

- 进入 ``Qlib`` 的根目录，该目录包含 ``setup.py`` 文件。
- 然后，请执行以下命令来安装环境依赖项并安装 ``Qlib``：

   .. code-block:: bash

      $ pip install numpy
      $ pip install --upgrade cython
      $ git clone https://github.com/microsoft/qlib.git && cd qlib
      $ python setup.py install

.. note::
   推荐使用 anaconda/miniconda 来设置环境。``Qlib`` 需要 lightgbm 和 pytorch 软件包，使用 pip 来安装它们。



使用以下代码来确保安装成功：

.. code-block:: python

   >>> import qlib
   >>> qlib.__version__
   <LATEST VERSION>