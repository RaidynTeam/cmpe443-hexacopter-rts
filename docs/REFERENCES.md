# References

From the task document:

* [1] K. Singh, "Modelling and Controls of a Hexacopter," Texas A&M University-Kingsville, 2018.
* [2] V. Artale, C. Milazzo, A. Ricciardello, "Mathematical Modeling of Hexacopter,"
  Applied Mathematical Sciences, vol. 7, no. 97, pp. 4805-4811, 2013.
  <https://doi.org/10.12988/ams.2013.37385>
* [3] A. Alaimo, V. Artale, C. Milazzo, A. Ricciardello, "Mathematical Modeling and Control
  of a Hexacopter," ICUAS 2013, Atlanta, GA.
* [4] K. V. Rao, A. T. Mathew, "Dynamic modeling and control of a hexacopter using PID and
  back stepping controllers," EPSCICON 2018, Thrissur, India.
* [5] T. Bresciani, "Modelling, Identification and Control of a Quadrotor Helicopter,"
  MSc thesis, Lund University, 2008.

Extra sources used for the simulator:

* [6] D.-K. Le, T.-K. Nam, "A study on the modeling of a hexacopter," Journal of the Korean
  Society of Marine Engineering, vol. 39, no. 10, pp. 1023-1030, 2015.
  <https://koreascience.kr/article/JAKO201504641502010.pdf>
  Used for: equations of motion (called "LN" in `model.py`).
* [7] G.-X. Du, Q. Quan, K.-Y. Cai, "Controllability Analysis and Degraded Control for a Class
  of Hexacopters Subject to Rotor Failures," arXiv:1307.0276.
  <https://arxiv.org/abs/1307.0276>
  Used for: parameter values, Table I (called "Du" in `params.py`).
* [8] L. Lorusso, "GPS-based trajectory tracking technique for an unmanned hexacopter in
  fire-detection missions," Master's thesis, Politecnico di Torino, 2018.
  <https://webthesis.biblio.polito.it/8386/1/tesi.pdf>
  Used for: checking the signs of Omega and the yaw torque (eq. 2.36-2.37).
