## Other libraries on Matplotlib

seaborn, pandas `.plot`, mplfinance and Prophet draw on Matplotlib axes, so `ax.set_xscale("busday", ...)` applies. Set the scale after the library has drawn.
