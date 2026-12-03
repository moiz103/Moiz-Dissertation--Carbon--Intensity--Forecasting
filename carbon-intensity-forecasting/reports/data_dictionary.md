# Data dictionary

| Column | Type | Description |
|---|---|---|
| gen_gas | float64 | Outturn generation/share for gas (known only after the fact) |
| gen_coal | float64 | Outturn generation/share for coal (known only after the fact) |
| gen_nuclear | float64 | Outturn generation/share for nuclear (known only after the fact) |
| gen_wind | float64 | Outturn generation/share for wind (known only after the fact) |
| gen_wind_emb | float64 | Outturn generation/share for wind_emb (known only after the fact) |
| gen_hydro | float64 | Outturn generation/share for hydro (known only after the fact) |
| gen_imports | float64 | Outturn generation/share for imports (known only after the fact) |
| gen_biomass | float64 | Outturn generation/share for biomass (known only after the fact) |
| gen_other | float64 | Outturn generation/share for other (known only after the fact) |
| gen_solar | float64 | Outturn generation/share for solar (known only after the fact) |
| gen_storage | float64 | Outturn generation/share for storage (known only after the fact) |
| gen_generation | float64 | Outturn generation/share for generation (known only after the fact) |
| neso_file_intensity | float64 | carbon_intensity column of the NESO historic file (inconsistent from March 2026, not used) |
| gen_low_carbon | float64 | Outturn generation/share for low_carbon (known only after the fact) |
| gen_zero_carbon | float64 | Outturn generation/share for zero_carbon (known only after the fact) |
| gen_renewable | float64 | Outturn generation/share for renewable (known only after the fact) |
| gen_fossil | float64 | Outturn generation/share for fossil (known only after the fact) |
| gen_gas_perc | float64 | Outturn generation/share for gas_perc (known only after the fact) |
| gen_coal_perc | float64 | Outturn generation/share for coal_perc (known only after the fact) |
| gen_nuclear_perc | float64 | Outturn generation/share for nuclear_perc (known only after the fact) |
| gen_wind_perc | float64 | Outturn generation/share for wind_perc (known only after the fact) |
| gen_wind_emb_perc | float64 | Outturn generation/share for wind_emb_perc (known only after the fact) |
| gen_hydro_perc | float64 | Outturn generation/share for hydro_perc (known only after the fact) |
| gen_imports_perc | float64 | Outturn generation/share for imports_perc (known only after the fact) |
| gen_biomass_perc | float64 | Outturn generation/share for biomass_perc (known only after the fact) |
| gen_other_perc | float64 | Outturn generation/share for other_perc (known only after the fact) |
| gen_solar_perc | float64 | Outturn generation/share for solar_perc (known only after the fact) |
| gen_storage_perc | float64 | Outturn generation/share for storage_perc (known only after the fact) |
| gen_generation_perc | float64 | Outturn generation/share for generation_perc (known only after the fact) |
| gen_low_carbon_perc | float64 | Outturn generation/share for low_carbon_perc (known only after the fact) |
| gen_zero_carbon_perc | float64 | Outturn generation/share for zero_carbon_perc (known only after the fact) |
| gen_renewable_perc | float64 | Outturn generation/share for renewable_perc (known only after the fact) |
| gen_fossil_perc | float64 | Outturn generation/share for fossil_perc (known only after the fact) |
| neso_forecast | float64 | NESO published forecast from the Carbon Intensity API (latest issued, not fixed lead) |
| neso_actual | float64 | NESO estimated actual intensity from the Carbon Intensity API |
| fuel_mix_intensity | float64 | Intensity reconstructed from NESO fuel shares with factors fitted to the API actual |
| target | float64 | Half-hourly GB carbon intensity, gCO2/kWh (Carbon Intensity API actual, gaps filled) |
| target_source | str | api, interpolated (gap up to 3 h), fuel_mix (longer gap), glitch_* (bad API value replaced); evaluate on api rows only |
| wx_inverness__temperature_2m | float64 | temperature_2m at inverness (short-range archived forecast, interpolated to 30 min) |
| wx_inverness__wind_speed_100m | float64 | wind_speed_100m at inverness (short-range archived forecast, interpolated to 30 min) |
| wx_inverness__shortwave_radiation | float64 | shortwave_radiation at inverness (short-range archived forecast, interpolated to 30 min) |
| wx_inverness__cloud_cover | float64 | cloud_cover at inverness (short-range archived forecast, interpolated to 30 min) |
| wx_edinburgh__temperature_2m | float64 | temperature_2m at edinburgh (short-range archived forecast, interpolated to 30 min) |
| wx_edinburgh__wind_speed_100m | float64 | wind_speed_100m at edinburgh (short-range archived forecast, interpolated to 30 min) |
| wx_edinburgh__shortwave_radiation | float64 | shortwave_radiation at edinburgh (short-range archived forecast, interpolated to 30 min) |
| wx_edinburgh__cloud_cover | float64 | cloud_cover at edinburgh (short-range archived forecast, interpolated to 30 min) |
| wx_dogger_bank__temperature_2m | float64 | temperature_2m at dogger_bank (short-range archived forecast, interpolated to 30 min) |
| wx_dogger_bank__wind_speed_100m | float64 | wind_speed_100m at dogger_bank (short-range archived forecast, interpolated to 30 min) |
| wx_dogger_bank__shortwave_radiation | float64 | shortwave_radiation at dogger_bank (short-range archived forecast, interpolated to 30 min) |
| wx_dogger_bank__cloud_cover | float64 | cloud_cover at dogger_bank (short-range archived forecast, interpolated to 30 min) |
| wx_hornsea__temperature_2m | float64 | temperature_2m at hornsea (short-range archived forecast, interpolated to 30 min) |
| wx_hornsea__wind_speed_100m | float64 | wind_speed_100m at hornsea (short-range archived forecast, interpolated to 30 min) |
| wx_hornsea__shortwave_radiation | float64 | shortwave_radiation at hornsea (short-range archived forecast, interpolated to 30 min) |
| wx_hornsea__cloud_cover | float64 | cloud_cover at hornsea (short-range archived forecast, interpolated to 30 min) |
| wx_east_anglia_offshore__temperature_2m | float64 | temperature_2m at east_anglia_offshore (short-range archived forecast, interpolated to 30 min) |
| wx_east_anglia_offshore__wind_speed_100m | float64 | wind_speed_100m at east_anglia_offshore (short-range archived forecast, interpolated to 30 min) |
| wx_east_anglia_offshore__shortwave_radiation | float64 | shortwave_radiation at east_anglia_offshore (short-range archived forecast, interpolated to 30 min) |
| wx_east_anglia_offshore__cloud_cover | float64 | cloud_cover at east_anglia_offshore (short-range archived forecast, interpolated to 30 min) |
| wx_irish_sea__temperature_2m | float64 | temperature_2m at irish_sea (short-range archived forecast, interpolated to 30 min) |
| wx_irish_sea__wind_speed_100m | float64 | wind_speed_100m at irish_sea (short-range archived forecast, interpolated to 30 min) |
| wx_irish_sea__shortwave_radiation | float64 | shortwave_radiation at irish_sea (short-range archived forecast, interpolated to 30 min) |
| wx_irish_sea__cloud_cover | float64 | cloud_cover at irish_sea (short-range archived forecast, interpolated to 30 min) |
| wx_hampshire__temperature_2m | float64 | temperature_2m at hampshire (short-range archived forecast, interpolated to 30 min) |
| wx_hampshire__wind_speed_100m | float64 | wind_speed_100m at hampshire (short-range archived forecast, interpolated to 30 min) |
| wx_hampshire__shortwave_radiation | float64 | shortwave_radiation at hampshire (short-range archived forecast, interpolated to 30 min) |
| wx_hampshire__cloud_cover | float64 | cloud_cover at hampshire (short-range archived forecast, interpolated to 30 min) |
| wx_cornwall__temperature_2m | float64 | temperature_2m at cornwall (short-range archived forecast, interpolated to 30 min) |
| wx_cornwall__wind_speed_100m | float64 | wind_speed_100m at cornwall (short-range archived forecast, interpolated to 30 min) |
| wx_cornwall__shortwave_radiation | float64 | shortwave_radiation at cornwall (short-range archived forecast, interpolated to 30 min) |
| wx_cornwall__cloud_cover | float64 | cloud_cover at cornwall (short-range archived forecast, interpolated to 30 min) |
| wx_cambridgeshire__temperature_2m | float64 | temperature_2m at cambridgeshire (short-range archived forecast, interpolated to 30 min) |
| wx_cambridgeshire__wind_speed_100m | float64 | wind_speed_100m at cambridgeshire (short-range archived forecast, interpolated to 30 min) |
| wx_cambridgeshire__shortwave_radiation | float64 | shortwave_radiation at cambridgeshire (short-range archived forecast, interpolated to 30 min) |
| wx_cambridgeshire__cloud_cover | float64 | cloud_cover at cambridgeshire (short-range archived forecast, interpolated to 30 min) |
| wx_london__temperature_2m | float64 | temperature_2m at london (short-range archived forecast, interpolated to 30 min) |
| wx_london__wind_speed_100m | float64 | wind_speed_100m at london (short-range archived forecast, interpolated to 30 min) |
| wx_london__shortwave_radiation | float64 | shortwave_radiation at london (short-range archived forecast, interpolated to 30 min) |
| wx_london__cloud_cover | float64 | cloud_cover at london (short-range archived forecast, interpolated to 30 min) |
| wx_birmingham__temperature_2m | float64 | temperature_2m at birmingham (short-range archived forecast, interpolated to 30 min) |
| wx_birmingham__wind_speed_100m | float64 | wind_speed_100m at birmingham (short-range archived forecast, interpolated to 30 min) |
| wx_birmingham__shortwave_radiation | float64 | shortwave_radiation at birmingham (short-range archived forecast, interpolated to 30 min) |
| wx_birmingham__cloud_cover | float64 | cloud_cover at birmingham (short-range archived forecast, interpolated to 30 min) |
| wx_manchester__temperature_2m | float64 | temperature_2m at manchester (short-range archived forecast, interpolated to 30 min) |
| wx_manchester__wind_speed_100m | float64 | wind_speed_100m at manchester (short-range archived forecast, interpolated to 30 min) |
| wx_manchester__shortwave_radiation | float64 | shortwave_radiation at manchester (short-range archived forecast, interpolated to 30 min) |
| wx_manchester__cloud_cover | float64 | cloud_cover at manchester (short-range archived forecast, interpolated to 30 min) |
| wxda_inverness__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at inverness (day-ahead forecast, interpolated to 30 min) |
| wxda_inverness__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at inverness (day-ahead forecast, interpolated to 30 min) |
| wxda_inverness__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at inverness (day-ahead forecast, interpolated to 30 min) |
| wxda_inverness__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at inverness (day-ahead forecast, interpolated to 30 min) |
| wxda_inverness__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at inverness (day-ahead forecast, interpolated to 30 min) |
| wxda_inverness__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at inverness (day-ahead forecast, interpolated to 30 min) |
| wxda_inverness__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at inverness (day-ahead forecast, interpolated to 30 min) |
| wxda_inverness__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at inverness (day-ahead forecast, interpolated to 30 min) |
| wxda_edinburgh__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at edinburgh (day-ahead forecast, interpolated to 30 min) |
| wxda_edinburgh__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at edinburgh (day-ahead forecast, interpolated to 30 min) |
| wxda_edinburgh__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at edinburgh (day-ahead forecast, interpolated to 30 min) |
| wxda_edinburgh__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at edinburgh (day-ahead forecast, interpolated to 30 min) |
| wxda_edinburgh__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at edinburgh (day-ahead forecast, interpolated to 30 min) |
| wxda_edinburgh__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at edinburgh (day-ahead forecast, interpolated to 30 min) |
| wxda_edinburgh__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at edinburgh (day-ahead forecast, interpolated to 30 min) |
| wxda_edinburgh__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at edinburgh (day-ahead forecast, interpolated to 30 min) |
| wxda_dogger_bank__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at dogger_bank (day-ahead forecast, interpolated to 30 min) |
| wxda_dogger_bank__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at dogger_bank (day-ahead forecast, interpolated to 30 min) |
| wxda_dogger_bank__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at dogger_bank (day-ahead forecast, interpolated to 30 min) |
| wxda_dogger_bank__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at dogger_bank (day-ahead forecast, interpolated to 30 min) |
| wxda_dogger_bank__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at dogger_bank (day-ahead forecast, interpolated to 30 min) |
| wxda_dogger_bank__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at dogger_bank (day-ahead forecast, interpolated to 30 min) |
| wxda_dogger_bank__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at dogger_bank (day-ahead forecast, interpolated to 30 min) |
| wxda_dogger_bank__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at dogger_bank (day-ahead forecast, interpolated to 30 min) |
| wxda_hornsea__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at hornsea (day-ahead forecast, interpolated to 30 min) |
| wxda_hornsea__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at hornsea (day-ahead forecast, interpolated to 30 min) |
| wxda_hornsea__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at hornsea (day-ahead forecast, interpolated to 30 min) |
| wxda_hornsea__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at hornsea (day-ahead forecast, interpolated to 30 min) |
| wxda_hornsea__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at hornsea (day-ahead forecast, interpolated to 30 min) |
| wxda_hornsea__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at hornsea (day-ahead forecast, interpolated to 30 min) |
| wxda_hornsea__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at hornsea (day-ahead forecast, interpolated to 30 min) |
| wxda_hornsea__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at hornsea (day-ahead forecast, interpolated to 30 min) |
| wxda_east_anglia_offshore__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at east_anglia_offshore (day-ahead forecast, interpolated to 30 min) |
| wxda_east_anglia_offshore__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at east_anglia_offshore (day-ahead forecast, interpolated to 30 min) |
| wxda_east_anglia_offshore__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at east_anglia_offshore (day-ahead forecast, interpolated to 30 min) |
| wxda_east_anglia_offshore__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at east_anglia_offshore (day-ahead forecast, interpolated to 30 min) |
| wxda_east_anglia_offshore__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at east_anglia_offshore (day-ahead forecast, interpolated to 30 min) |
| wxda_east_anglia_offshore__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at east_anglia_offshore (day-ahead forecast, interpolated to 30 min) |
| wxda_east_anglia_offshore__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at east_anglia_offshore (day-ahead forecast, interpolated to 30 min) |
| wxda_east_anglia_offshore__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at east_anglia_offshore (day-ahead forecast, interpolated to 30 min) |
| wxda_irish_sea__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at irish_sea (day-ahead forecast, interpolated to 30 min) |
| wxda_irish_sea__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at irish_sea (day-ahead forecast, interpolated to 30 min) |
| wxda_irish_sea__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at irish_sea (day-ahead forecast, interpolated to 30 min) |
| wxda_irish_sea__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at irish_sea (day-ahead forecast, interpolated to 30 min) |
| wxda_irish_sea__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at irish_sea (day-ahead forecast, interpolated to 30 min) |
| wxda_irish_sea__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at irish_sea (day-ahead forecast, interpolated to 30 min) |
| wxda_irish_sea__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at irish_sea (day-ahead forecast, interpolated to 30 min) |
| wxda_irish_sea__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at irish_sea (day-ahead forecast, interpolated to 30 min) |
| wxda_hampshire__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at hampshire (day-ahead forecast, interpolated to 30 min) |
| wxda_hampshire__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at hampshire (day-ahead forecast, interpolated to 30 min) |
| wxda_hampshire__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at hampshire (day-ahead forecast, interpolated to 30 min) |
| wxda_hampshire__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at hampshire (day-ahead forecast, interpolated to 30 min) |
| wxda_hampshire__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at hampshire (day-ahead forecast, interpolated to 30 min) |
| wxda_hampshire__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at hampshire (day-ahead forecast, interpolated to 30 min) |
| wxda_hampshire__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at hampshire (day-ahead forecast, interpolated to 30 min) |
| wxda_hampshire__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at hampshire (day-ahead forecast, interpolated to 30 min) |
| wxda_cornwall__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at cornwall (day-ahead forecast, interpolated to 30 min) |
| wxda_cornwall__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at cornwall (day-ahead forecast, interpolated to 30 min) |
| wxda_cornwall__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at cornwall (day-ahead forecast, interpolated to 30 min) |
| wxda_cornwall__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at cornwall (day-ahead forecast, interpolated to 30 min) |
| wxda_cornwall__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at cornwall (day-ahead forecast, interpolated to 30 min) |
| wxda_cornwall__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at cornwall (day-ahead forecast, interpolated to 30 min) |
| wxda_cornwall__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at cornwall (day-ahead forecast, interpolated to 30 min) |
| wxda_cornwall__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at cornwall (day-ahead forecast, interpolated to 30 min) |
| wxda_cambridgeshire__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at cambridgeshire (day-ahead forecast, interpolated to 30 min) |
| wxda_cambridgeshire__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at cambridgeshire (day-ahead forecast, interpolated to 30 min) |
| wxda_cambridgeshire__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at cambridgeshire (day-ahead forecast, interpolated to 30 min) |
| wxda_cambridgeshire__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at cambridgeshire (day-ahead forecast, interpolated to 30 min) |
| wxda_cambridgeshire__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at cambridgeshire (day-ahead forecast, interpolated to 30 min) |
| wxda_cambridgeshire__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at cambridgeshire (day-ahead forecast, interpolated to 30 min) |
| wxda_cambridgeshire__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at cambridgeshire (day-ahead forecast, interpolated to 30 min) |
| wxda_cambridgeshire__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at cambridgeshire (day-ahead forecast, interpolated to 30 min) |
| wxda_london__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at london (day-ahead forecast, interpolated to 30 min) |
| wxda_london__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at london (day-ahead forecast, interpolated to 30 min) |
| wxda_london__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at london (day-ahead forecast, interpolated to 30 min) |
| wxda_london__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at london (day-ahead forecast, interpolated to 30 min) |
| wxda_london__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at london (day-ahead forecast, interpolated to 30 min) |
| wxda_london__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at london (day-ahead forecast, interpolated to 30 min) |
| wxda_london__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at london (day-ahead forecast, interpolated to 30 min) |
| wxda_london__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at london (day-ahead forecast, interpolated to 30 min) |
| wxda_birmingham__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at birmingham (day-ahead forecast, interpolated to 30 min) |
| wxda_birmingham__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at birmingham (day-ahead forecast, interpolated to 30 min) |
| wxda_birmingham__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at birmingham (day-ahead forecast, interpolated to 30 min) |
| wxda_birmingham__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at birmingham (day-ahead forecast, interpolated to 30 min) |
| wxda_birmingham__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at birmingham (day-ahead forecast, interpolated to 30 min) |
| wxda_birmingham__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at birmingham (day-ahead forecast, interpolated to 30 min) |
| wxda_birmingham__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at birmingham (day-ahead forecast, interpolated to 30 min) |
| wxda_birmingham__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at birmingham (day-ahead forecast, interpolated to 30 min) |
| wxda_manchester__temperature_2m_previous_day1 | float64 | temperature_2m_previous_day1 at manchester (day-ahead forecast, interpolated to 30 min) |
| wxda_manchester__temperature_2m_previous_day2 | float64 | temperature_2m_previous_day2 at manchester (day-ahead forecast, interpolated to 30 min) |
| wxda_manchester__wind_speed_100m_previous_day1 | float64 | wind_speed_100m_previous_day1 at manchester (day-ahead forecast, interpolated to 30 min) |
| wxda_manchester__wind_speed_100m_previous_day2 | float64 | wind_speed_100m_previous_day2 at manchester (day-ahead forecast, interpolated to 30 min) |
| wxda_manchester__shortwave_radiation_previous_day1 | float64 | shortwave_radiation_previous_day1 at manchester (day-ahead forecast, interpolated to 30 min) |
| wxda_manchester__shortwave_radiation_previous_day2 | float64 | shortwave_radiation_previous_day2 at manchester (day-ahead forecast, interpolated to 30 min) |
| wxda_manchester__cloud_cover_previous_day1 | float64 | cloud_cover_previous_day1 at manchester (day-ahead forecast, interpolated to 30 min) |
| wxda_manchester__cloud_cover_previous_day2 | float64 | cloud_cover_previous_day2 at manchester (day-ahead forecast, interpolated to 30 min) |
