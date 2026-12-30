# -*- coding: utf-8 -*-
# Full author list can be found in .zenodo.json file
# DOI:10.5281/zenodo.3475498
#
# Review Status for Classified or Controlled Information by NRL
# -------------------------------------------------------------
# DISTRIBUTION STATEMENT A: Approved for public release. Distribution is
# unlimited.
# ----------------------------------------------------------------------------
"""Test some of the spacecraft method functions."""

import datetime as dt
import numpy as np
import pytest
import warnings

import pysat
from pysatMissions.methods import spacecraft as mm_sc


def add_ecef(inst):
    """Add ECEF position to pysat_testing instrument."""

    # Maintain each as unit vector to simplify checks.
    inst['position_ecef_x'] = [0.0, 0.0, 0.0, 1.0, 1.0, 0.0]
    inst['position_ecef_y'] = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
    inst['position_ecef_z'] = [0.0, 1.0, 1.0, 0.0, 0.0, 0.0]
    return


def add_ecef_vel(inst):
    """Add ECEF velocity to pysat_testing instrument."""

    # Maintain each as unit vector to simplify checks.
    inst['velocity_ecef_x'] = [1.0, 1.0, 0.0, 0.0, 0.0, 0.0]
    inst['velocity_ecef_y'] = [0.0, 0.0, 1.0, 1.0, 0.0, 0.0]
    inst['velocity_ecef_z'] = [0.0, 0.0, 0.0, 0.0, 1.0, 1.0]
    return


def add_fake_data(inst):
    """Add an arbitrary vector to a pysat_testing instrument."""

    inst['ax'] = np.ones(6)
    inst['ay'] = np.zeros(6)
    inst['az'] = np.zeros(6)
    return


class TestBasics(object):
    """Unit tests for aacgmv2 methods."""

    def setup_method(self):
        """Create a clean testing setup before each method."""

        self.testInst = pysat.Instrument(platform='pysat', name='testing',
                                         num_samples=6, clean_level='clean',
                                         use_header=True)
        self.testInst.custom_attach(add_ecef)
        self.reftime = dt.datetime(2009, 1, 1)
        return

    def teardown_method(self):
        """Clean up test environment after tests."""

        del self.testInst, self.reftime
        return

    def eval_targets(self, targets):
        """Evaluate addition of new data targets to instrument."""

        for target in targets:
            assert target in self.testInst.data.keys(), \
                "{:s} not found in data".format(target)
            # By default, endpoints will be NaNs.  Ignore these.
            assert not np.isnan(self.testInst[target][1:-1]).any(), \
                "NaN values found in {:s}".format(target)
            assert target in self.testInst.meta.data.index, \
                "{:s} not found in metadata".format(target)
        return

    def test_calculate_ecef_velocity(self):
        """Test `calculate_ecef_velocity` helper function."""

        self.testInst.custom_attach(mm_sc.calculate_ecef_velocity)
        self.testInst.load(date=self.reftime)
        targets = ['velocity_ecef_x', 'velocity_ecef_y', 'velocity_ecef_z']
        self.eval_targets(targets)
        return

    def test_calculate_ecef_velocity_deprecation(self):
        """Test `calculate_ecef_velocity` helper function."""

        self.testInst.custom_attach(mm_sc.calculate_ecef_velocity)
        warnings.simplefilter("always", DeprecationWarning)
        with warnings.catch_warnings(record=True) as war:
            self.testInst.load(date=self.reftime)
        warn_msgs = ["`calculate_ecef_velocity` has been deprecated"]

        pysat.utils.testing.eval_warnings(war, warn_msgs)
        return

    def test_add_ram_pointing_sc_attitude_vectors(self):
        """Test `add_ram_pointing_sc_attitude_vectors` helper function."""

        self.testInst.custom_attach(add_ecef_vel)
        self.testInst.custom_attach(mm_sc.add_ram_pointing_sc_attitude_vectors)
        self.testInst.load(date=self.reftime)

        # X-hat vector should match velocity
        assert np.all(self.testInst['sc_xhat_ecef_x']
                      == self.testInst['velocity_ecef_x'])
        assert np.all(self.testInst['sc_xhat_ecef_y']
                      == self.testInst['velocity_ecef_y'])
        assert np.all(self.testInst['sc_xhat_ecef_z']
                      == self.testInst['velocity_ecef_z'])

        # Z-hat vector should match - position
        assert np.all(self.testInst['sc_zhat_ecef_x']
                      == -self.testInst['position_ecef_x'])
        assert np.all(self.testInst['sc_zhat_ecef_y']
                      == -self.testInst['position_ecef_y'])
        assert np.all(self.testInst['sc_zhat_ecef_z']
                      == -self.testInst['position_ecef_z'])

        # Y-hat vector should be orthogonal
        assert np.all(self.testInst['sc_yhat_ecef_x']
                      == [0.0, 0.0, 1.0, 0.0, 0.0, -1.0])
        assert np.all(self.testInst['sc_yhat_ecef_y']
                      == [0.0, -1.0, 0.0, 0.0, 1.0, 0.0])
        assert np.all(self.testInst['sc_yhat_ecef_z']
                      == [1.0, 0.0, 0.0, -1.0, 0.0, 0.0])
        return

    def test_project_ecef_vector_onto_sc(self):
        """Test `project_ecef_vector_onto_sc` helper function."""

        self.testInst.custom_attach(add_ecef_vel)
        self.testInst.custom_attach(mm_sc.add_ram_pointing_sc_attitude_vectors)
        self.testInst.custom_attach(add_fake_data)
        self.testInst.custom_attach(mm_sc.project_ecef_vector_onto_sc,
                                    args=['ax', 'ay', 'az', 'bx', 'by', 'bz'])
        self.testInst.load(date=self.reftime)

        assert np.all(self.testInst['bx'] == [1.0, 1.0, 0.0, 0.0, 0.0, 0.0])
        assert np.all(self.testInst['by'] == [0.0, 0.0, 1.0, 0.0, 0.0, -1.0])
        assert np.all(self.testInst['bz'] == [0.0, 0.0, 0.0, -1.0, -1.0, 0.0])
        return

    def test_project_ecef_vector_onto_sc_with_meta(self):
        """Test `project_ecef_vector_onto_sc` assigns optional metadata."""

        meta = (
            {self.testInst.meta.labels.units: 'm/s',
             self.testInst.meta.labels.name: 'Projected X'},
            {self.testInst.meta.labels.units: 'm/s',
             self.testInst.meta.labels.name: 'Projected Y'},
            {self.testInst.meta.labels.units: 'm/s',
             self.testInst.meta.labels.name: 'Projected Z'},
        )
        self.testInst.custom_attach(add_ecef_vel)
        self.testInst.custom_attach(mm_sc.add_ram_pointing_sc_attitude_vectors)
        self.testInst.custom_attach(add_fake_data)
        self.testInst.custom_attach(mm_sc.project_ecef_vector_onto_sc,
                                    args=['ax', 'ay', 'az', 'bx', 'by', 'bz'],
                                    kwargs={'meta': meta})
        self.testInst.load(date=self.reftime)

        for label, expected in zip(['bx', 'by', 'bz'], meta):
            assert self.testInst.meta[label, self.testInst.meta.labels.units] \
                == expected[self.testInst.meta.labels.units]
            assert self.testInst.meta[label, self.testInst.meta.labels.name] \
                == expected[self.testInst.meta.labels.name]
        return

    @pytest.mark.parametrize('drop_vars', [
        ['position_ecef_x'],
        ['position_ecef_y'],
        ['position_ecef_z'],
        ['position_ecef_x', 'position_ecef_y', 'position_ecef_z'],
    ])
    def test_calculate_ecef_velocity_missing_vars(self, drop_vars):
        """Test `calculate_ecef_velocity` raises KeyError on missing vars."""

        self.testInst.load(date=self.reftime)
        self.testInst.data = self.testInst.data.drop(columns=drop_vars)

        with warnings.catch_warnings():
            warnings.simplefilter('ignore', DeprecationWarning)
            with pytest.raises(KeyError) as exc_info:
                mm_sc.calculate_ecef_velocity(self.testInst)

        for var in drop_vars:
            assert var in str(exc_info.value)
        return

    def test_calculate_ecef_velocity_too_few_points(self):
        """Test `calculate_ecef_velocity` raises ValueError with <3 points."""

        short_inst = pysat.Instrument(platform='pysat', name='testing',
                                      num_samples=2, clean_level='clean',
                                      use_header=True)
        short_inst.load(date=self.reftime)
        short_inst['position_ecef_x'] = [0.0, 1.0]
        short_inst['position_ecef_y'] = [1.0, 0.0]
        short_inst['position_ecef_z'] = [0.0, 0.0]

        with warnings.catch_warnings():
            warnings.simplefilter('ignore', DeprecationWarning)
            with pytest.raises(ValueError, match='At least 3 data points'):
                mm_sc.calculate_ecef_velocity(short_inst)
        return

    @pytest.mark.parametrize('drop_vars', [
        ['position_ecef_x'],
        ['velocity_ecef_y'],
        ['position_ecef_x', 'position_ecef_y', 'position_ecef_z'],
        ['velocity_ecef_x', 'velocity_ecef_y', 'velocity_ecef_z'],
    ])
    def test_add_ram_pointing_missing_vars(self, drop_vars):
        """Test `add_ram_pointing_sc_attitude_vectors` missing var checks."""

        self.testInst.custom_attach(add_ecef_vel)
        self.testInst.load(date=self.reftime)
        self.testInst.data = self.testInst.data.drop(columns=drop_vars)

        with pytest.raises(KeyError) as exc_info:
            mm_sc.add_ram_pointing_sc_attitude_vectors(self.testInst)

        for var in drop_vars:
            assert var in str(exc_info.value)
        return

    @pytest.mark.parametrize('bad_mode', [
        'collinear', 'zero_velocity', 'zero_position', 'inf_position'
    ])
    def test_add_ram_pointing_non_orthogonal_raises(self, bad_mode):
        """Test degenerate finite inputs raise RuntimeError."""

        self.testInst.custom_attach(add_ecef_vel)
        self.testInst.load(date=self.reftime)
        idx0 = self.testInst.index[0]

        if bad_mode == 'collinear':
            self.testInst[idx0, 'velocity_ecef_x'] = 0.0
            self.testInst[idx0, 'velocity_ecef_y'] = 1.0
            self.testInst[idx0, 'velocity_ecef_z'] = 0.0
        elif bad_mode == 'zero_velocity':
            self.testInst[idx0, 'velocity_ecef_x'] = 0.0
            self.testInst[idx0, 'velocity_ecef_y'] = 0.0
            self.testInst[idx0, 'velocity_ecef_z'] = 0.0
        elif bad_mode == 'zero_position':
            self.testInst[idx0, 'position_ecef_x'] = 0.0
            self.testInst[idx0, 'position_ecef_y'] = 0.0
            self.testInst[idx0, 'position_ecef_z'] = 0.0
        elif bad_mode == 'inf_position':
            self.testInst[idx0, 'position_ecef_y'] = np.inf

        msg = 'Unit vector generation failure for 1 points.'
        with pytest.raises(RuntimeError, match=msg):
            mm_sc.add_ram_pointing_sc_attitude_vectors(self.testInst)
        return

    def test_add_ram_pointing_allows_nan_endpoints(self):
        """Test NaN endpoints from `calculate_ecef_velocity` are tolerated."""

        self.testInst.load(date=self.reftime)
        self.testInst['position_ecef_x'] = [1.0, 0.9, 0.7, 0.4, 0.0, -0.4]
        self.testInst['position_ecef_y'] = [0.0, 0.4, 0.7, 0.9, 1.0, 0.9]
        self.testInst['position_ecef_z'] = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

        with warnings.catch_warnings():
            warnings.simplefilter('ignore', DeprecationWarning)
            mm_sc.calculate_ecef_velocity(self.testInst)
        mm_sc.add_ram_pointing_sc_attitude_vectors(self.testInst)

        z_cols = ['sc_zhat_ecef_x', 'sc_zhat_ecef_y', 'sc_zhat_ecef_z']
        mag = np.linalg.norm(self.testInst[z_cols], axis=1)
        assert np.isnan(mag[0]) and np.isnan(mag[-1])
        assert np.allclose(mag[1:-1], 1.0)
        return

    def test_project_ecef_missing_all_attitude_vars(self):
        """Test `project_ecef_vector_onto_sc` raises when attitude missing."""

        self.testInst.custom_attach(add_fake_data)
        self.testInst.load(date=self.reftime)

        with pytest.raises(KeyError) as exc_info:
            mm_sc.project_ecef_vector_onto_sc(
                self.testInst, 'ax', 'ay', 'az', 'bx', 'by', 'bz')

        err = str(exc_info.value)
        assert 'sc_xhat_ecef_x' in err
        assert 'add_ram_pointing_sc_attitude_vectors' in err
        return

    def test_project_ecef_missing_single_attitude_var(self):
        """Test `project_ecef_vector_onto_sc` reports single missing sc var."""

        self.testInst.custom_attach(add_ecef_vel)
        self.testInst.custom_attach(mm_sc.add_ram_pointing_sc_attitude_vectors)
        self.testInst.custom_attach(add_fake_data)
        self.testInst.load(date=self.reftime)
        self.testInst.data = self.testInst.data.drop(
            columns=['sc_zhat_ecef_y'])

        with pytest.raises(KeyError) as exc_info:
            mm_sc.project_ecef_vector_onto_sc(
                self.testInst, 'ax', 'ay', 'az', 'bx', 'by', 'bz')

        err = str(exc_info.value)
        assert 'sc_zhat_ecef_y' in err
        assert 'add_ram_pointing_sc_attitude_vectors' in err
        return

    @pytest.mark.parametrize('drop_var', ['ax', 'ay', 'az'])
    def test_project_ecef_missing_input_vector(self, drop_var):
        """Test `project_ecef_vector_onto_sc` checks input vector labels."""

        self.testInst.custom_attach(add_ecef_vel)
        self.testInst.custom_attach(mm_sc.add_ram_pointing_sc_attitude_vectors)
        self.testInst.custom_attach(add_fake_data)
        self.testInst.load(date=self.reftime)
        self.testInst.data = self.testInst.data.drop(columns=[drop_var])

        with pytest.raises(KeyError, match=drop_var):
            mm_sc.project_ecef_vector_onto_sc(
                self.testInst, 'ax', 'ay', 'az', 'bx', 'by', 'bz')
        return

    @pytest.mark.parametrize('bad_meta', [
        [{}],
        [{}, {}, {}, {}],
        'abc',
        {'a': 1, 'b': 2, 'c': 3},
        42,
        [{}, 'not_a_dict', {}],
    ])
    def test_project_ecef_invalid_meta(self, bad_meta):
        """Test `project_ecef_vector_onto_sc` validates `meta` argument."""

        self.testInst.custom_attach(add_ecef_vel)
        self.testInst.custom_attach(mm_sc.add_ram_pointing_sc_attitude_vectors)
        self.testInst.custom_attach(add_fake_data)
        self.testInst.load(date=self.reftime)

        with pytest.raises(ValueError, match='sequence of three metadata'):
            mm_sc.project_ecef_vector_onto_sc(
                self.testInst, 'ax', 'ay', 'az', 'bx', 'by', 'bz',
                meta=bad_meta)
        assert 'bx' not in self.testInst.variables
        return
