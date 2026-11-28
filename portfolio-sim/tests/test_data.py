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


def test_calendar_keeps_only_the_reference_trading_days(tmp_path):
    (tmp_path / "in.csv").write_text("Date,Close\n2020-01-01,100\n2020-01-03,102\n")
    (tmp_path / "us.csv").write_text("Date,Close\n2020-01-01,50\n2020-01-02,51\n2020-01-03,52\n")
    px = load_prices({"IN": tmp_path / "in.csv", "US": tmp_path / "us.csv"}, calendar="IN")
    assert [d.day for d in px.index] == [1, 3]       # US-only day dropped
    assert px["US"].tolist() == [50, 52]
