from portfolio_sim.data import load_prices, load_series


def test_loads_niftyindices_format_and_merges_files(tmp_path):
    (tmp_path / "mid_1.csv").write_text(
        'Index Name,Date,Total Returns Index\nNIFTY MIDCAP 150,01 Apr 2005,"1,000.00"\nNIFTY MIDCAP 150,04 Apr 2005,1010.5\n')
    (tmp_path / "mid_2.csv").write_text(
        'Index Name,Date,Total Returns Index\nNIFTY MIDCAP 150,05-Apr-2005,1020\n')
    (tmp_path / "large.csv").write_text("Date,Close\n2005-04-01,2000\n2005-04-05,2040\n")
    s = load_series(tmp_path / "mid_*.csv")
    assert s.tolist() == [1000, 1010.5, 1020]
    px = load_prices({"L": tmp_path / "large.csv", "M": tmp_path / "mid_*.csv"})
    # 04 Apr missing for L -> forward filled
    assert px["L"].tolist() == [2000, 2000, 2040]
    assert px.index[0].month == 4 and px.index[0].day == 1
