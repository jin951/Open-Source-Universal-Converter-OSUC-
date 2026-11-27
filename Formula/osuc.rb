class Osuc < Formula
  include Language::Python::Virtualenv

  desc "Open Source Universal Converter (OSUC) - Offline file converter & background remover"
  homepage "https://github.com/jin951/Open-Source-Universal-Converter-OSUC-"
  head "https://github.com/jin951/Open-Source-Universal-Converter-OSUC-.git", branch: "main"
  license "MIT"

  depends_on "python@3.12"
  depends_on "ffmpeg"

  def install
    virtualenv_install_with_resources
  end

  test do
    system "#{bin}/osuc", "--help"
  end
end
