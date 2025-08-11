def prices_transform_data(df, country_code, mode='using', model = 'lstm', start_date=None, end_date=None, iteration=0):
    """
    Трансформує і повертає дані з таблиці PRICES.
    :param df: Початковий датафрейм.
    :param country_code: Код країни для фільтрації даних.
    :return: DataFrame з трансформованими даними.
    """
    try:
        if 'H25' in df.columns:
            df.drop(['H25'], axis=1, inplace=True)


        columns_to_round = [f"H{i}" for i in range(1, 25)]
        df[columns_to_round] = df[columns_to_round].round(2)

        # Перетворення широкого формату в довгий
        df_long = df.melt(
            id_vars=['Date', 'Country', 'Param'],
            value_vars=[f'H{i}' for i in range(1, 25)],
            var_name='Hour',
            value_name='Prices'
        )

        # Перетворення години в числовий формат
        df_long['Hour'] = df_long['Hour'].str.extract(r'(\d+)').astype(int)

        # Додавання часу в форматі UTC
        df_long['UTC_DateTime'] = pd.to_datetime(df_long['Date']) + pd.to_timedelta(df_long['Hour'] - 1, unit='h')

        # Сортування даних
        df_long = df_long.sort_values(by=['UTC_DateTime']).reset_index(drop=True)

        if mode != 'training' and iteration != 0:
            # Знаходимо останній індекс, де 'Value' **не є** NaN
            last_valid_index = df_long['Prices'].last_valid_index()
            # Обрізаємо датафрейм до цього індексу включно
            df_long = df_long.loc[:last_valid_index]

        null_object = df_long[df_long['Prices'].isnull()]
        na_object = df_long[df_long['Prices'].isna()]
        df_long.set_index('UTC_DateTime', inplace=True)
        df_long = fill_missing_periods(df_long, 'Prices')
        # Видалення пропущених значень
        # df_long = df_long.dropna(subset=['Prices'])
        df_long['Param'] = 'da_pr'
        # Розділення даних по змінній DataStatus
        df_pivot = df_long.pivot_table(
            index=['UTC_DateTime', 'Country'],
            columns='Param',
            values='Prices',
            aggfunc='first'
        ).reset_index()



        # Перейменування колонок для зручності
        if mode == 'training' or model in['tft','otft']:
            df_pivot.rename(columns={
                'da_pr': 'Price',
                'UTC_DateTime': 'DateTime'
            }, inplace=True)
        else:
            df_pivot.rename(columns={
                'da_pr': 'Actual_Price',
                'UTC_DateTime': 'DateTime'
            }, inplace=True)

        # Встановлення індексу
        df_pivot.set_index('DateTime', inplace=False)
        df_pivot.drop(['Country'], axis=1, inplace=True)


        # df_pivot['Actual_Price'] = df_pivot['Price'].shift(24)
        if model in ['tft', 'otft'] and start_date is not None:
            # Конвертуємо дати у datetime (з потрібним часом для end_date)
            start_datetime = datetime.combine(start_date, time(0, 0))  # 00:00:00
            end_datetime = datetime.combine(end_date, time(23, 0))  # 23:00:00
            # Створюємо повний діапазон з кроком 1 година
            full_range = pd.date_range(start=start_datetime, end=end_datetime, freq='h')
            # Розширюємо датафрейм, додаючи всі дати з діапазону
            # df_pivot = pd.DataFrame(index=full_range)
            df_pivot.set_index('DateTime', inplace=True)
            df_pivot = df_pivot.reindex(full_range)
            if 'DateTime' not in df_pivot.columns:
                df_pivot['DateTime'] = df_pivot.index
            # df_pivot['Price'].fillna(0.00,inplace=True)
            # df_pivot['Actual_Price'].fillna(0.00, inplace=True)
        # if country_code != 'DE_LU':
        #     df_pivot = df_pivot.drop(['Actual_Price'], axis=1)



        return df_pivot

    except Exception as e:
        print(f"Помилка під час обробки даних: {e}")
        return pd.DataFrame()


