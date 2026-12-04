result['avg_loss'] = 0.0
                    return result
                count = len(df)
                wins = df[df['pnl'] > 0]
                losses = df[df['pnl'] <= 0]
                if count > 0:
                    win_rate = len(wins) / count * 100
                else:
                    win_rate = 0.0
                if not df['r_multiple'].isna().all():
                    avg_r = df['r_multiple'].mean()
                else:
                    avg_r = 0.0
                if not wins.empty:
                    if not wins['r_multiple'].isna().all():
                        avg_win_r = wins['r_multiple'].mean()
                    else:
                        avg_win_r = 0.0
                else:
                    avg_win_r = 0.0
                if not losses.empty:
                    if not losses['r_multiple'].isna().all():
                        avg_loss_r = losses['r_multiple'].abs().mean()
                    else:
                        avg_loss_r = 0.0
                else:
                    avg_loss_r = 0.0
                if count > 0:
                    expectancy = (win_rate / 100 * avg_win_r) - ((100 - win_rate) / 100 * avg_loss_r)
                else:
                    expectancy = 0.0
                if not wins.empty:
                    sum_gain_r = wins['r_multiple'].sum()
                else:
                    sum_gain_r = 0.0
                if not losses.empty:
                    sum_loss_r = losses['r_multiple'].abs().sum()
                else:
                    sum_loss_r = 0.0
                if sum_loss_r != 0:
                    profit_factor = sum_gain_r / sum_loss_r
                else:
                    profit_factor = 0.0
                cum_r = df['r_multiple'].cumsum()
                peak = cum_r.expanding().max()
                drawdown = peak - cum_r
                if not drawdown.empty:
                    max_drawdown = drawdown.max()
                else:
                    max_drawdown = 0.0
                if not wins.empty:
                    avg_gain = wins['pnl'].mean()
                else:
                    avg_gain = 0.0
                if not losses.empty:
                    avg_loss = losses['pnl'].abs().mean()
                else:
                    avg_loss = 0.0
                result = {}
                result['count'] = count
                result['win_rate'] = win_rate
                result['avg_r'] = avg_r
                result['expectancy'] = expectancy
                result['profit_factor'] = profit_factor
                result['max_drawdown'] = max_drawdown
                result['avg_gain'] = avg_gain
                result['avg_loss'] = avg_loss
                return result

            metrics_data = {}
            metrics_data['Métrique'] = []
            metrics_data['Métrique'].append('Nombre de trades')
            metrics_data['Métrique'].append('Win rate')
            metrics_data['Métrique'].append('Avg R')
            metrics_data['Métrique'].append('Expectancy')
            metrics_data['Métrique'].append('Profit factor')
            metrics_data['Métrique'].append('Max drawdown (R)')
            metrics_data['Métrique'].append('Gain moyen (CAD)')
            metrics_data['Métrique'].append('Perte moyenne (CAD)')
            for setup_name in setup_groups:
                if setup_name == "Global":
                    df_filtered = df_trades
                else:
                    df_filtered = df_trades[df_trades['setup'] == setup_name]
                metrics = compute_metrics(df_filtered)
                column = []
                column.append(f"{metrics['count']}")
                column.append(f"{metrics['win_rate']:.1f}%")
                column.append(f"{metrics['avg_r']:.2f}R")
                column.append(f"{metrics['expectancy']:.2f}R")
                column.append(f"{metrics['profit_factor']:.2f}")
                column.append(f"-{metrics['max_drawdown']:.2f}R")
                column.append(f"{metrics['avg_gain']:.2f} CAD")
                column.append(f"{metrics['avg_loss']:.2f} CAD")
                metrics_data[setup_name] = column
            df_table = pd.DataFrame(metrics_data)
            html_table = df_table.to_html(
                index=False,
                escape=False,
                classes="perf-table",
                border=0
            )
            st.markdown(
                html_table,
                unsafe_allow_html=True
            )

render_dashboard()

# ---------- Footer ----------
st.markdown(
    '<div class="footer">NorthSentinel Trading \u2022 Forex Sniper 7-12 \u2022 August, 2026 \u00a9</div>',
    unsafe_allow_html=True
)
