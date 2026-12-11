import numpy
import stamina
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from tiled.client import from_uri
from lmfit.models import GaussianModel, ConstantModel


def fit_peak_center(x, y, with_background=True):
    """Fit a Gaussian to (x, y) and return center."""
    model = GaussianModel()
    params = model.make_params()
    # Initial guesses: peak position at max intensity, width from FWHM-ish estimate
    params["center"].set(value=x[numpy.argmax(y)], min=x.min(), max=x.max())
    params["sigma"].set(value=(x.max() - x.min()) / 10, min=0)
    params["amplitude"].set(value=(y.max() - y.min()) * (x.max() - x.min()) / 10, min=0)

    if with_background:
        bg = ConstantModel(prefix="b")
        params.update(bg.make_params(c=y.min()))
        model = model + bg

    result = model.fit(y, params, x=x)
    return result.params["center"]


client = from_uri("http://localhost:8000", api_key="secret")


@stamina.retry(on=KeyError, attempts=3)
def fetch_result(uid):
    ds = client["raw", uid, "primary"].read()
    return ds


def data(request):
    uid = request.path_params["uid"]
    x_key = request.query_params["x"]
    y_key = request.query_params["y"]
    ds = fetch_result(uid)
    x = ds[x_key].data
    y = ds[y_key].data
    center = fit_peak_center(x, y)
    client["processed"].write_array(center, key=uid)
    return JSONResponse({"result_uid": uid})


routes = [Route("/{uid}", data, methods=["POST"])]
app = Starlette(routes=routes)
