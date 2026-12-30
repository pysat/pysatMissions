# Full author list can be found in .zenodo.json file
# DOI:10.5281/zenodo.3475498
#
# Review Status for Classified or Controlled Information by NRL
# -------------------------------------------------------------
# DISTRIBUTION STATEMENT A: Approved for public release. Distribution is
# unlimited.
# ----------------------------------------------------------------------------
"""Default routines for projecting values onto vectors for pysat instruments."""

import numpy as np
import warnings


def _check_required_vars(inst, req_vars, hint=None):
    """Check that required variables exist in a pysat Instrument.

    Parameters
    ----------
    inst : pysat.Instrument
        Instrument object to inspect.
    req_vars : sequence of str
        Variable names expected to exist in `inst`.
    hint : str or NoneType
        Optional hint appended to the error message if variables are missing.
        (default=None)

    Raises
    ------
    KeyError
        If any variable in `req_vars` is missing from `inst.variables`.

    """

    missing = [var for var in req_vars if var not in inst.variables]
    if missing:
        msg = 'Missing required instrument variable(s): {:s}.'.format(
            ', '.join(missing))
        if hint is not None:
            msg = ' '.join((msg, hint))
        raise KeyError(msg)

    return


def _validate_meta(meta):
    """Validate optional metadata sequence for three projected components.

    Parameters
    ----------
    meta : sequence of dict or NoneType
        Optional sequence of three metadata dictionaries.

    Raises
    ------
    ValueError
        If `meta` is not None and is not a sequence of three dicts.

    """

    if meta is not None:
        if (isinstance(meta, (str, bytes, dict))
                or not hasattr(meta, '__len__')
                or len(meta) != 3
                or not all(isinstance(item, dict) for item in meta)):
            raise ValueError(' '.join((
                '`meta` must be a sequence of three metadata',
                'dictionaries.')))

    return


def add_ram_pointing_sc_attitude_vectors(inst):
    """Add attitude vectors for spacecraft assuming ram pointing.

    Presumes spacecraft is pointed along the velocity vector (x), z is
    generally nadir pointing (positive towards Earth), and y completes the
    right handed system (generally southward).

    Parameters
    ----------
    inst : pysat.Instrument
        Instrument object

    Raises
    ------
    KeyError
        If required ECEF position or velocity variables are missing from `inst`.
    RuntimeError
        If generated unit vectors are not finite or not sufficiently orthogonal
        at points with non-NaN inputs.

    Notes
    -----
    Modifies pysat.Instrument object in place to include S/C attitude
    unit vectors, expressed in ECEF basis. Vectors are named
    sc_(x,y,z)hat_ecef_(x,y,z).
    sc_xhat_ecef_x is the spacecraft unit vector along x (positive along
    velocity vector) reported in ECEF, ECEF x-component.

    Expects velocity and position of spacecraft in Earth Centered
    Earth Fixed (ECEF) coordinates to be in the instrument object
    and named velocity_ecef_(x,y,z) and position_ecef_(x,y,z)

    Adds attitude vectors for spacecraft in the ECEF basis by calculating
    the scalar product of each attitude vector with each component of ECEF.

    """

    pos_vars = ['position_ecef_x', 'position_ecef_y', 'position_ecef_z']
    vel_vars = ['velocity_ecef_x', 'velocity_ecef_y', 'velocity_ecef_z']
    _check_required_vars(inst, pos_vars + vel_vars)

    valid_inputs = ~(np.any(np.isnan(np.asarray(inst[vel_vars])), axis=1)
                     | np.any(np.isnan(np.asarray(inst[pos_vars])), axis=1))

    # Ram pointing is along velocity vector
    inst[['sc_xhat_ecef_x', 'sc_xhat_ecef_y', 'sc_xhat_ecef_z']] = normalize(
        inst[vel_vars])

    # Begin with z along Nadir (towards Earth)
    # if orbit isn't perfectly circular, then the s/c z vector won't
    # point exactly along nadir. However, nadir pointing is close enough
    # to the true z (in the orbital plane) that we can use it to get y,
    # and use x and y to get the real z
    inst[['sc_zhat_ecef_x', 'sc_zhat_ecef_y', 'sc_zhat_ecef_z']] = normalize(
        -inst[pos_vars])

    # get y vector assuming right hand rule
    # Z x X = Y
    inst[['sc_yhat_ecef_x', 'sc_yhat_ecef_y', 'sc_yhat_ecef_z']] = np.cross(
        inst[['sc_zhat_ecef_x', 'sc_zhat_ecef_y', 'sc_zhat_ecef_z']],
        inst[['sc_xhat_ecef_x', 'sc_xhat_ecef_y', 'sc_xhat_ecef_z']],
        axis=1)
    # Normalize since Xhat and Zhat from above may not be orthogonal
    inst[['sc_yhat_ecef_x', 'sc_yhat_ecef_y', 'sc_yhat_ecef_z']] = normalize(
        inst[['sc_yhat_ecef_x', 'sc_yhat_ecef_y', 'sc_yhat_ecef_z']])

    # Strictly, need to recalculate Zhat so that it is consistent with RHS
    # just created
    # Z = X x Y
    inst[['sc_zhat_ecef_x', 'sc_zhat_ecef_y', 'sc_zhat_ecef_z']] = np.cross(
        inst[['sc_xhat_ecef_x', 'sc_xhat_ecef_y', 'sc_xhat_ecef_z']],
        inst[['sc_yhat_ecef_x', 'sc_yhat_ecef_y', 'sc_yhat_ecef_z']],
        axis=1)

    # Adding metadata
    for v in ['x', 'y', 'z']:
        for u in ['x', 'y', 'z']:
            inst.meta['sc_{:}hat_ecef_{:}'.format(v, u)] = {
                inst.meta.labels.units: '',
                inst.meta.labels.name: 'SC {:}-unit vector, ECEF-{:}'.format(
                    v, u),
                inst.meta.labels.desc: ' '.join((
                    'S/C attitude ({:}-direction, ram) unit vector,'.format(v),
                    'expressed in ECEF basis, {:}-component'.format(u)))}

    # Check what magnitudes we get
    mag = np.linalg.norm(
        inst[['sc_zhat_ecef_x', 'sc_zhat_ecef_y', 'sc_zhat_ecef_z']],
        axis=1)
    bad = (np.abs(mag - 1) > 1e-9) | (valid_inputs & ~np.isfinite(mag))
    idx, = np.where(bad)
    if len(idx) > 0:
        raise RuntimeError(' '.join(('Unit vector generation failure for',
                                     '{:} points. Not'.format(len(idx)),
                                     'sufficiently orthogonal.')))

    return


def calculate_ecef_velocity(inst):
    """Calculate spacecraft velocity in ECEF frame.

    .. deprecated:: 0.4.0
      This function is no longer needed with the deprecation of
      `missions_ephem`. Better calculations are available through geospacepy
      and skyfield. `calculate_ecef_velocity` will be removed in versions 0.5.0+

    Parameters
    ----------
    inst : pysat.Instrument
        Instrument object

    Raises
    ------
    KeyError
        If required ECEF position variables are missing from `inst`.
    ValueError
        If `inst` contains fewer than 3 data points.

    Notes
    -----
    Presumes that the spacecraft position in ECEF is in the input instrument
    object as position_ecef_(x,y,z). Uses a symmetric difference to calculate
    the velocity thus endpoints will be set to NaN. Routine should be run using
    pysat data padding feature to create valid end points.

    Modifies pysat.Instrument object in place to include ECEF velocity
    using naming scheme velocity_ecef_(x,y,z)

    """

    warnings.warn(' '.join(("`calculate_ecef_velocity` has been deprecated and",
                            "will be removed in pysatMissions 0.5.0+.",
                            "Use `geospacepy` or `skyfield` instead.")),
                  DeprecationWarning, stacklevel=2)

    pos_vars = ['position_ecef_x', 'position_ecef_y', 'position_ecef_z']
    _check_required_vars(inst, pos_vars)

    if len(inst.index) < 3:
        raise ValueError(' '.join((
            'At least 3 data points are required to calculate ECEF',
            'velocity.')))

    def get_vel_from_pos(x):
        vel = (x.values[2:] - x.values[0:-2]) / 2.
        return vel

    vel_x = get_vel_from_pos(inst['position_ecef_x'])
    vel_y = get_vel_from_pos(inst['position_ecef_y'])
    vel_z = get_vel_from_pos(inst['position_ecef_z'])

    inst[1:-1, 'velocity_ecef_x'] = vel_x
    inst[1:-1, 'velocity_ecef_y'] = vel_y
    inst[1:-1, 'velocity_ecef_z'] = vel_z

    for v in ['x', 'y', 'z']:
        inst.meta['velocity_ecef_{:}'.format(v)] = {
            inst.meta.labels.units: 'km/s',
            inst.meta.labels.name: 'ECEF {:}-velocity'.format(v),
            inst.meta.labels.desc: ' '.join(('Velocity of satellite calculated',
                                             'with respect to ECEF frame.'))}
    return


def project_ecef_vector_onto_sc(inst, x_label, y_label, z_label,
                                new_x_label, new_y_label, new_z_label,
                                meta=None):
    """Express input vector using s/c attitude directions.

    x - ram pointing
    y - generally southward
    z - generally nadir

    Parameters
    ----------
    inst : pysat.Instrument
        Instrument object containing spacecraft attitude unit vectors and
        input ECEF vector components.
    x_label : string
        Label used to get ECEF-X component of vector to be projected
    y_label : string
        Label used to get ECEF-Y component of vector to be projected
    z_label : string
        Label used to get ECEF-Z component of vector to be projected
    new_x_label : string
        Label used to set X component of projected vector
    new_y_label : string
        Label used to set Y component of projected vector
    new_z_label : string
        Label used to set Z component of projected vector
    meta : array_like of dicts (None)
        Dicts contain metadata to be assigned.

    Raises
    ------
    KeyError
        If required spacecraft attitude vectors or input vector components
        are missing from `inst`.
    ValueError
        If `meta` is not None and is not a sequence of three metadata dicts.

    """

    sc_vars = ['sc_{:s}hat_ecef_{:s}'.format(v, u)
               for v in ['x', 'y', 'z'] for u in ['x', 'y', 'z']]
    _check_required_vars(
        inst, sc_vars,
        hint='Run `add_ram_pointing_sc_attitude_vectors` first.')
    _check_required_vars(inst, [x_label, y_label, z_label])
    _validate_meta(meta)

    xx = inst['sc_xhat_ecef_x']
    xy = inst['sc_xhat_ecef_y']
    xz = inst['sc_xhat_ecef_z']

    yx = inst['sc_yhat_ecef_x']
    yy = inst['sc_yhat_ecef_y']
    yz = inst['sc_yhat_ecef_z']

    zx = inst['sc_zhat_ecef_x']
    zy = inst['sc_zhat_ecef_y']
    zz = inst['sc_zhat_ecef_z']

    inst[new_x_label] = inst[x_label] * xx + inst[y_label] * xy + inst[
        z_label] * xz
    inst[new_y_label] = inst[x_label] * yx + inst[y_label] * yy + inst[
        z_label] * yz
    inst[new_z_label] = inst[x_label] * zx + inst[y_label] * zy + inst[
        z_label] * zz

    if meta is not None:
        inst.meta[new_x_label] = meta[0]
        inst.meta[new_y_label] = meta[1]
        inst.meta[new_z_label] = meta[2]

    return


def normalize(vector):
    """Normalize a time-series of vectors.

    Parameters
    ----------
    vector : pds.DataFrame
        A time-series consisting of vector components at each time step.

    Returns
    -------
    norm_vector : pds.DataFrame
        The normalized version of vector

    """

    norm_vector = vector.div(np.linalg.norm(vector, axis=1), axis=0)

    return norm_vector
