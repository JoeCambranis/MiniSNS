import os
import unittest
import logging
import vtk, qt, ctk, slicer
import vtkmodules.vtkRenderingOpenGL2
from vtkmodules.vtkFiltersSources import vtkConeSource
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
import re
import SimpleITK as sitk
import numpy as np 
import sitkUtils 

#
# SNS1 Last Update: Augst, 2024 --> Adition of virtual active tip
#

class SNS1(ScriptedLoadableModule):
  """Uses ScriptedLoadableModule base class, available at:
  https://github.com/Slicer/Slicer/blob/master/Base/Python/slicer/ScriptedLoadableModule.py
  """

  def __init__(self, parent):
    ScriptedLoadableModule.__init__(self, parent)
    self.parent.title = "SNS Module"  # TODO: make this more human readable by adding spaces
    self.parent.title = "SNS Module"  # TODO: make this more human readable by adding spaces
    self.parent.categories = ["Examples"]  # TODO: set categories (folders where the module shows up in the module selector)
    self.parent.dependencies = ["VolumeResliceDriver", "CreateModels", "PointToLineRegistration"]  # TODO: add here list of module names that this module requires
    self.parent.contributors = ["Joeana Cambranis"]  # TODO: replace with "Firstname Lastname (Organization)"
    # TODO: update with short description of the module and a link to online module documentation
    self.parent.helpText = """
This is testing to a Surgical Navigation System module. Using Ultrasound imaging and Electromagnetic Tracking. 
"""
    
    self.parent.acknowledgementText = """
This file was modify by Joeana Cambranis :B
"""

    # Additional initialization step after application startup is complete
    slicer.app.connect("startupCompleted()", registerSampleData)

#
# Register sample data sets in Sample Data module
#

def registerSampleData():
  """
  Add data sets to Sample Data module.
  """
  # It is always recommended to provide sample data for users to make it easy to try the module,
  # but if no sample data is available then this method (and associated startupCompeted signal connection) can be removed.

  import SampleData
  iconsPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons')

  # To ensure that the source code repository remains small (can be downloaded and installed quickly)
  # it is recommended to store data sets that are larger than a few MB in a Github release.

  # SNS11
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='SNS1',
    sampleName='SNS11',
    # Thumbnail should have size of approximately 260x280 pixels and stored in Resources/Icons folder.
    # It can be created by Screen Capture module, "Capture all views" option enabled, "Number of images" set to "Single".
    thumbnailFileName=os.path.join(iconsPath, 'SNS11.png'),
    # Download URL and target file name
    uris="https://github.com/Slicer/SlicerTestingData/releases/download/SHA256/998cb522173839c78657f4bc0ea907cea09fd04e44601f17c82ea27927937b95",
    fileNames='SNS11.nrrd',
    # Checksum to ensure file integrity. Can be computed by this command:
    #  import hashlib; print(hashlib.sha256(open(filename, "rb").read()).hexdigest())
    checksums = 'SHA256:998cb522173839c78657f4bc0ea907cea09fd04e44601f17c82ea27927937b95',
    # This node name will be used when the data set is loaded
    nodeNames='SNS11'
  )

  # SNS12
  SampleData.SampleDataLogic.registerCustomSampleDataSource(
    # Category and sample name displayed in Sample Data module
    category='SNS1',
    sampleName='SNS12',
    thumbnailFileName=os.path.join(iconsPath, 'SNS12.png'),
    # Download URL and target file name
    uris="https://github.com/Slicer/SlicerTestingData/releases/download/SHA256/1a64f3f422eb3d1c9b093d1a18da354b13bcf307907c66317e2463ee530b7a97",
    fileNames='SNS12.nrrd',
    checksums = 'SHA256:1a64f3f422eb3d1c9b093d1a18da354b13bcf307907c66317e2463ee530b7a97',
    # This node name will be used when the data set is loaded
    nodeNames='SNS12'
  )

#
# SNS1Widget
#

class SNS1Widget(ScriptedLoadableModuleWidget, VTKObservationMixin):
  """Uses ScriptedLoadableModuleWidget base class, available at:
  https://github.com/Slicer/Slicer/blob/master/Base/Python/slicer/ScriptedLoadableModule.py
  """

  def __init__(self, parent=None):
    """
    Called when the user opens the module the first time and the widget is initialized.
    """
    ScriptedLoadableModuleWidget.__init__(self, parent)
    VTKObservationMixin.__init__(self) 
    self.logic = None
    self._parameterNode = None
    self._updatingGUIFromParameterNode = False
    self.connectorNode = None
    self.resliceLogic = slicer.modules.volumereslicedriver.logic()
    self.imageNode = None
    self.CBStatus = 0
    #self.red = None
    self.probeNode = None
    self.layoutManager = None
    self.depths = [6,7,8,9,10,11,12,13,14,15] # -----------add up to 20 for future procedures
    self.depthTest = 0
    self.count = 0
    self.countSNS = 0
    self.countSNS2 = 0
    self.countTrad = 0
    self.AZcount = 0
    self.opacityValue = 0.5
    self.xradio = 0
    self.yradio = 0
    self.xradio2 = 0
    self.yradio2 = 0
    self.radiusXParameter = 0
    self.radiusYParameter = 0
    self.opValue = 50
    self.vopacityValue = 1
    self.VirtualLengthValue = 150
    # self.VirtualPathValue = -150
    self.needlesize = 100
    self.activesize = -10
    self.Vactivesize = 10 
    self.ABZCenter = -5
    self.needlecreated = 0
    self.NScount = 0
    self.TScount = 0
    #self.transformNode = None 
    self.ellips = vtk.vtkParametricEllipsoid()
    self.ellips2 = vtk.vtkParametricEllipsoid()
    self.coneDown = vtk.vtkConeSource()
    self.coneUp = vtk.vtkConeSource()
    self.modelsLogic = slicer.modules.models.logic() 
    self.ellipsSource = vtk.vtkParametricFunctionSource()
    self.ellipsSource2 = vtk.vtkParametricFunctionSource()
    self.ellipsSource3 = vtk.vtkParametricFunctionSource()
    slicer.mymod = self #--------------------------------------------permits calling in python interactor. 
    self.connectCheck = 0 
    #for Us calibrations trasnforms
    self.outputRegistrationTransformNode = slicer.vtkMRMLLinearTransformNode() 
    slicer.mrmlScene.AddNode(self.outputRegistrationTransformNode)
    self.outputRegistrationTransformNode.SetName('ImageToProbe')
    #for probe position
    self.ProbeOriTransformNode = slicer.vtkMRMLLinearTransformNode() 
    slicer.mrmlScene.AddNode(self.ProbeOriTransformNode)
    self.ProbeOriTransformNode.SetName('ProbeOrientation')
    #for clamp position
    self.clampOriTransformNode = slicer.vtkMRMLLinearTransformNode() 
    slicer.mrmlScene.AddNode(self.clampOriTransformNode)
    self.clampOriTransformNode.SetName('ClampOrientation')
    #for guider calibration
    self.GuiderTransformNode = slicer.vtkMRMLLinearTransformNode() 
    slicer.mrmlScene.AddNode(self.GuiderTransformNode)
    self.GuiderTransformNode.SetName('GuiderCalib')
    self.AblationTransformNode = slicer.vtkMRMLLinearTransformNode() 
    slicer.mrmlScene.AddNode(self.AblationTransformNode)
    self.AblationTransformNode.SetName('AblationOrientation')
    self.VlengthTransformNode = slicer.vtkMRMLLinearTransformNode()
    slicer.mrmlScene.AddNode(self.VlengthTransformNode)
    self.VlengthTransformNode.SetName('virtualLengthOrientation')
    self.NeedleTransformNode = slicer.vtkMRMLLinearTransformNode() 
    slicer.mrmlScene.AddNode(self.NeedleTransformNode)
    self.NeedleTransformNode.SetName('AplicatorNode')
    self.ATPTransformNode = slicer.vtkMRMLLinearTransformNode() 
    slicer.mrmlScene.AddNode(self.ATPTransformNode)
    self.ATPTransformNode.SetName('ActiveTip')
    self.ABCenterTransformNode = slicer.vtkMRMLLinearTransformNode() 
    slicer.mrmlScene.AddNode(self.ABCenterTransformNode)
    self.ABCenterTransformNode.SetName('AblationCenter')
    self.VlengthTransformNode2 = slicer.vtkMRMLLinearTransformNode()
    slicer.mrmlScene.AddNode(self.VlengthTransformNode2)
    self.VlengthTransformNode2.SetName('NeedlePathLength')
    self.VATPTransformNode = slicer.vtkMRMLLinearTransformNode()  
    slicer.mrmlScene.AddNode(self.VATPTransformNode)
    self.VATPTransformNode.SetName('VirtualActiveTip')
      
    #added today (May27,2024)
    self.PhantomNode = slicer.vtkMRMLLinearTransformNode() # <---- IMPORTANT
    slicer.mrmlScene.AddNode(self.PhantomNode)
    self.PhantomRegNode = slicer.vtkMRMLLinearTransformNode() # <---- IMPORTANT
    slicer.mrmlScene.AddNode(self.PhantomRegNode)
    self.PhantomRegNode.SetName('PhantomRegist')
    
    #Server transforms to use
    self.ServerProbeToTracker = slicer.vtkMRMLLinearTransformNode() # <---- new transformNode to attached boradcasting data
    slicer.mrmlScene.AddNode(self.ServerProbeToTracker) # Add it to the scene --> trasnform#6
    self.ServerGuiderToTracker = slicer.vtkMRMLLinearTransformNode() # <---- new transformNode to attached boradcasting data
    #slicer.mrmlScene.AddNode(self.ServerGuiderToTracker) # Add it to the scene --> trasnform#7
    self.ServerNeedleToTracker = slicer.vtkMRMLLinearTransformNode()
    
    self.needleModel = slicer.modules.createmodels.logic().CreateNeedle(150, 1, 2.5, False)
    self.needleModel.SetName('Virtual_Path')
    self.modelDisplayNode = self.needleModel.GetDisplayNode()
    self.modelDisplayNode.SetColor(0.13,0.87,0.745)
    self.needleModel2 = slicer.modules.createmodels.logic().CreateNeedle(250, 1, 1, False)
    self.needleModel2.SetName('Virtual_Path_long')
    self.modelDisplayNode6 = self.needleModel2.GetDisplayNode()
    self.modelDisplayNode6.SetColor(0.137,0.922,0.793)
    self.modelDisplayNode6.SetOpacity(0.20)
  #######Change this path:
    self.probeModel = slicer.util.loadModel('U:/Documents/0.LoadModels/Models/CanonProbe.stl')
    self.modelDisplayNode2 = self.probeModel.GetDisplayNode()
    self.modelDisplayNode2.SetColor(0,0.5,0.1)
  #######Change this path:
    self.cubeModel = slicer.util.loadModel('U:/Documents/0.LoadModels/Models/guideclampPart1-3.stl')
    
    #self.cubeModel.SetName('NeedleGuiderSensor')
    self.modelDisplayNode3 = self.cubeModel.GetDisplayNode()
    self.modelDisplayNode3.SetColor(0.13,0.87,0.745)
    self.needleModel3 = slicer.modules.createmodels.logic().CreateNeedle(350, 1, 1, False)
    self.needleModel3.SetName('Virtual_Path_long_needle')
    self.modelDisplayNode9 = self.needleModel3.GetDisplayNode()
    self.modelDisplayNode9.SetColor(1,0.78,0.129)
    self.modelDisplayNode9.SetOpacity(0.20)
    
    #cones code
    
    self.coneDown.SetResolution(100)
    self.coneDown.SetHeight(100)
    self.coneDown.SetRadius(30)
    self.coneDown.SetCenter(0,0,50)
    self.coneDown.SetDirection(0,0,-1)
    self.coneDown.Update()
    self.coneDown2 = self.modelsLogic.AddModel(self.coneDown.GetOutput())
    self.coneDown2.SetName('Cone_Down')
    self.modelDisplayNode11 = self.coneDown2.GetDisplayNode()
    self.modelDisplayNode11.SetVisibility(True)
    self.modelDisplayNode11.SetColor(1,0,0)
    self.modelDisplayNode11.SetSliceIntersectionVisibility(False) #2D visualization
    self.modelDisplayNode11.SetSliceIntersectionThickness(1)
    self.modelDisplayNode11.SetOpacity(0.20)
    self.modelDisplayNode11.SetVisibility3D(False)
    
    self.coneUp.SetResolution(100)
    self.coneUp.SetHeight(100)
    self.coneUp.SetRadius(30)
    self.coneUp.SetCenter(0,0,-50)
    self.coneUp.SetDirection(0,0,1)
    self.coneUp.Update()
    self.coneUp2 = self.modelsLogic.AddModel(self.coneUp.GetOutput())
    self.coneUp2.SetName('Cone_Up')
    self.modelDisplayNode12 = self.coneUp2.GetDisplayNode()
    self.modelDisplayNode12.SetVisibility(True)
    self.modelDisplayNode12.SetColor(0,.5,1)
    self.modelDisplayNode12.SetSliceIntersectionVisibility(False) #2D visualization
    self.modelDisplayNode12.SetSliceIntersectionThickness(1)
    self.modelDisplayNode12.SetOpacity(0.20)
    self.modelDisplayNode12.SetVisibility3D(False)
    
    #Transformation matrices, for calibrations attachement and starting positions
    
    #Guider Calibration (starting at 10 cm, which is half of what we have rn /change to 13 in future) and clamp orientation (to make it look nice)
    
    #change on May 29, 2024. GOOD CALIBRATIONS
    self.GuiderCalib = vtk.vtkMatrix4x4()
    self.GuiderCalib.DeepCopy((1, 0, 0.0471, -12.6995,0, 1, -0.0783, -12.1047, 0, 0, 0.9958, 100, 0,0,0,1))  #Guider start at 10 cm depth , change to your own calibration matrix 
    self.ClampOri = vtk.vtkMatrix4x4()
    self.ClampOri.DeepCopy((0.861629, 0.0124003, -0.507387, 0, -0.507538, 0.0210515, -0.861372, 0, 0, 0.999701, 0.0244322, 0, 0,0,0,1)) #8th item shoudl be: -6.07153E-18
    #self.ClampOri.DeepCopy((0.258819, 0, -0.965926, 0, -0.965926, 0, -0.258819, 0, 0, 1, 0, 0, 0,0,0,1))
    
    #for saving data
    self.GuiderTip = vtk.vtkMatrix4x4() #save guider virtual tip
    self.Guidervirtual_AT = vtk.vtkMatrix4x4()
    self.NeedleTip = vtk.vtkMatrix4x4()
    self.Needle_AT = vtk.vtkMatrix4x4()
    
    
    #Ablation zone ellipsoides and virtual lengthts 
    self.ablationOri = vtk.vtkMatrix4x4()
    self.ablationOri.DeepCopy((1, 1.48319e-16, -6.85216e-17, 0,  -1.9082e-17, 1.11022e-16, -1, 0, -1.48319e-16, 1, 2.498e-16, 0, 0, 0, 0, 1 ))
    self.VirtualLenght = vtk.vtkMatrix4x4()
    self.VirtualLenght.DeepCopy((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 100, 0, 0, 0, 1 ))
    self.ActiveTipPos = vtk.vtkMatrix4x4()
    self.ActiveTipPos.DeepCopy((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1 ))
    self.ablationCenter = vtk.vtkMatrix4x4()
    self.ablationCenter.DeepCopy((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1 ))
    self.VirtualLenght2 = vtk.vtkMatrix4x4()
    self.VirtualLenght2.DeepCopy((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 200, 0, 0, 0, 1 ))
    self.VActiveTipPos = vtk.vtkMatrix4x4() 
    self.VActiveTipPos.DeepCopy((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1 )) 

    
    #Phantom calibration, for registration to the EM world and  
    self.PhantomRegist = vtk.vtkMatrix4x4()
    self.PhantomRegist2 = vtk.vtkMatrix4x4()
    #self.PhantomRegist.DeepCopy((-0.998409, 0.0218944, 0.0519626, 35.3255, -0.0524722, -0.0233819, -0.998349, -1066.08, -0.0206433, -0.999487, 0.0244935, -189.704, 0,0,0,1))
    
    #Depth calibration matrices, probe model orientation.
    self.imageToProbe = vtk.vtkMatrix4x4()
    self.imageToProbe.DeepCopy((1, 0, 0, 0,0, 1, 0, 0, 0, 0, 1, 0, 0,0,0,1))
    
    #Probe model position
    self.ProbeOri = vtk.vtkMatrix4x4()
    self.ProbeOri.DeepCopy(( 0.0516046, -0.0368447, -0.997988, 96.901, 0.998115, -0.0313346, 0.0527681, 30.404, -0.0332158, -0.99883, 0.0351582, 9.90597, 0,0,0,1))

    #All calibrations (US Probe) --> Last update: May 27, 2024
    self.imageToProbe6 = vtk.vtkMatrix4x4()
    self.imageToProbe6.DeepCopy((-0.004, 0.099, 0.003, -91.892, -0.099, -0.004, 0.004, 58.88, 0.004, -0.003, 0.009, 28.965, 0,0,0,1))
 
    self.imageToProbe7 = vtk.vtkMatrix4x4()
    self.imageToProbe7.DeepCopy((-0.007, 0.114, 0.003, -101.219, -0.112, -0.007, 0.003, 68.572, 0.003, -0.003, 0.113, 29.2, 0,0,0,1))
   
    self.imageToProbe8 = vtk.vtkMatrix4x4()
    self.imageToProbe8.DeepCopy((-0.007, 0.129, 0.002, -112.604, -0.126, -0.007, 0.003, 77.563, 0.003, -0.002, 0.128, 28.849, 0, 0, 0, 1))
    
    self.imageToProbe9 = vtk.vtkMatrix4x4()
    self.imageToProbe9.DeepCopy((-0.008, 0.141, 0.003, -120.948, -0.14, -0.009, 0.005, 87.14, 0.005, -0.003, 0.141, 28.744, 0, 0, 0, 1))

    self.imageToProbe10 = vtk.vtkMatrix4x4()
    self.imageToProbe10.DeepCopy((-0.01, 0.155, 0.003, -130.536, -0.155, -0.01, 0.003, 97.124, 0.003, -0.002, 0.155, 29.605, 0, 0, 0, 1))

    self.imageToProbe11 = vtk.vtkMatrix4x4()
    self.imageToProbe11.DeepCopy((-0.01, 0.169, 0.007, -141.006, -0.17, -0.011, 0.011, 106.975, 0.011, -0.006, 0.17, 27.605, 0,0,0,1))

    self.imageToProbe12 = vtk.vtkMatrix4x4()
    self.imageToProbe12.DeepCopy((-0.01, 0.184, 0.011, -153.027, -0.183, -0.01, 0.007, 115.352, 0.008, -0.01, 0.184, 31.583, 0,0,0,1))
    
    self.imageToProbe13 = vtk.vtkMatrix4x4()
    self.imageToProbe13.DeepCopy((0.006, 0.193, 0.019, -169.114, 0.201, -0.006, -0.001, -119.220, -0.000, 0.018, -0.197, -40.563, 0,0,0,1))

    self.imageToProbe14 = vtk.vtkMatrix4x4()
    self.imageToProbe14.DeepCopy((0.013, 0.207, 0.019, -183.523, 0.211, -0.013, 0.002, -122.051, 0.003, 0.019, -0.209, -43.911, 0,0,0,1))
    
    self.imageToProbe15 = vtk.vtkMatrix4x4()
    self.imageToProbe15.DeepCopy((0.015, 0.222, 0.008, -196.102, 0.225, -0.015, 0.001, -129.521, 0.002, 0.008, -0.224, -37.638, 0,0,0,1))

    self.imageToProbe16 = vtk.vtkMatrix4x4()
    self.imageToProbe16.DeepCopy((0.026, 0.243, -0.004, -208.9, 0.243, -0.026, 0, -137.331, -0.001, -0.004, -0.244, -20.158, 0, 0, 0, 1))

    self.imageToProbe17 = vtk.vtkMatrix4x4()
    self.imageToProbe17.DeepCopy((0.024, 0.257, -0.002, -217.609, 0.257, -0.024, -0.007, -145.95, -0.007, -0.002, -0.258, -16.978, 0, 0, 0, 1))

    self.imageToProbe18 = vtk.vtkMatrix4x4()
    self.imageToProbe18.DeepCopy((0.027, 0.27, -0.005, -228.86, 0.272, -0.027, -0.001, -153.869, -0.002, -0.005, -0.272, -18.899, 0, 0, 0, 1))
    
    self.imageToProbe19 = vtk.vtkMatrix4x4()
    self.imageToProbe19.DeepCopy((0.03, 0.283, -0.009, -240.357, 0.286, -0.029, 0.002, -160.394, 0.001, -0.009, -0.286, -16.796, 0, 0, 0, 1))

    self.imageToProbe20 = vtk.vtkMatrix4x4()
    self.imageToProbe20.DeepCopy((0.029, 0.298, 0.002, -250.45, 0.3, -0.029, -0.001, -169.63, 0, 0.002, -0.301, -22.58, 0, 0, 0, 1))


  def setup(self):
    """
    Called when the user opens the module the first time and the widget is initialized.
    """
    ScriptedLoadableModuleWidget.setup(self)
    
    # This sets the view being used to the view you want -- it works
    slicer.app.layoutManager().setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutFourUpView)
    slicer.app.layoutManager().sliceWidget('Yellow').setVisible(0)
    slicer.app.layoutManager().sliceWidget('Green').setVisible(0)
    
    #This defines which type of button you are using 
    self.conContainer = ctk.ctkCollapsibleButton()
    #This is what the button will say 
    self.conContainer.text = "Connection Parameters"
    #Thiss actually creates that button
    self.layout.addWidget(self.conContainer)
    #This creates a variable that describes layout within this collapsible button 
    self.conLayout = qt.QFormLayout(self.conContainer)
    
    #Declare the server IP and server port
    
    #Type of widget 
    self.inputIPLineEdit = qt.QLineEdit()
    #This sets a placehoder example of what should be inputted to the line edit 
    self.inputIPLineEdit.setPlaceholderText("127.0.0.1")
    #This is the help tooltip 
    self.inputIPLineEdit.toolTip = "Put the IP address of your ultrasound device here"
    #Name of the textbox
    self.IPLabel = qt.QLabel("Server IP:")
    if slicer.mrmlScene.GetNodesByClass("vtkMRMLSequenceNode").GetNumberOfItems() == 0:
      self.conLayout.addRow(self.IPLabel, self.inputIPLineEdit)
    
    #This code block is the exact same as the one above only it asks for the server port 
    self.layout.addWidget(self.conContainer)
    self.inputPortLineEdit = qt.QLineEdit()
    self.inputPortLineEdit.setPlaceholderText("18944")
    self.inputPortLineEdit.setValidator(qt.QIntValidator())
    self.inputPortLineEdit.toolTip = "Put the Port of your ultrasound device here"
    self.portLabel = qt.QLabel("Sever Port:")
    if slicer.mrmlScene.GetNodesByClass("vtkMRMLSequenceNode").GetNumberOfItems() == 0:
      self.conLayout.addRow(self.portLabel, self.inputPortLineEdit)
      
    #This is a push button 
    self.connectButton = qt.QPushButton()
    self.connectButton.setDefault(False)
    #This button says connect 
    self.connectButton.text = "Connect"
    self.connectButton.enabled = True
    #help tooltip that explains the funciton 
    self.connectButton.toolTip = "Connects to Ultrasound"
    #adds the widget to the layout 
    if slicer.mrmlScene.GetNodesByClass("vtkMRMLSequenceNode").GetNumberOfItems() == 0:
      self.conLayout.addWidget(self.connectButton)
   
    #This defines which type of button you are using 
    self.usContainer = ctk.ctkCollapsibleButton()
    #This is what the button will say 
    self.usContainer.text = "Ultrasound Information"
    #Thiss actually creates that button
    self.layout.addWidget(self.usContainer)
    #This creates a variable that describes layout within this collapsible button 
    self.usLayout = qt.QFormLayout(self.usContainer)
      
    # Combobox for image selection
    self.imageSelector = slicer.qMRMLNodeComboBox()
    self.imageSelector.nodeTypes = ["vtkMRMLScalarVolumeNode"]
    self.imageSelector.selectNodeUponCreation = True
    #self.imageSelector.addEnabled = False
    #self.imageSelector.removeEnabled = False
    #self.imageSelector.noneEnabled = True
    self.imageSelector.showHidden = False
    self.imageSelector.showChildNodeTypes = False
    self.imageSelector.enabled = False
    self.imageSelector.setMRMLScene( slicer.mrmlScene )
    self.imageSelector.setToolTip( "Pick the image to be used." )
    self.usLayout.addRow("US Volume: ", self.imageSelector)
    
    #US depth selection
    # Combobox for image selection
    self.depthSelector = qt.QComboBox()
    self.depthSelector.addItems(self.depths)
    self.depthSelector.enabled = True
    self.depthSelector.setToolTip( "Pick the ultrasound depth being used." )
    self.depthLabel = qt.QLabel("US Depth:")
    #self.usLayout.addRow(qt.QLabel("US Depth:"), self.segLabel)
    self.usLayout.addRow(self.depthLabel, self.depthSelector)
    
    #maybe add image selector for the CT?
    
    #ABLATION PARAMETERS
    self.abContainer = ctk.ctkCollapsibleButton()
    #This is what the button will say 
    self.abContainer.text = "Ablation Parameters"
    #Thiss actually creates that button
    self.layout.addWidget(self.abContainer)
    #This creates a variable that describes layout within this collapsible button 
    self.abLayout = qt.QFormLayout(self.abContainer)
    
    #this is the textbox to add the ablation sizes
    #Type of widget 
    self.XRadiusInput = qt.QLineEdit()
    #This sets a placehoder example of what should be inputted to the line edit 
    self.XRadiusInput.setPlaceholderText("cm")
    #This is the help tooltip 
    self.XRadiusInput.toolTip = "Write the A diameter/X diameter of the estimated ablation zone in cm"
    #Name of the textbox
    self.XRLabel = qt.QLabel("A/X Diameter:")
    self.abLayout.addRow(self.XRLabel, self.XRadiusInput)
    
    #Type of widget 
    self.YRadiusInput = qt.QLineEdit()
    #This sets a placehoder example of what should be inputted to the line edit 
    self.YRadiusInput.setPlaceholderText("cm")
    #This is the help tooltip 
    self.YRadiusInput.toolTip = "Write the B diameter/Y diameter of the estimated ablation zone in cm"
    #Name of the textbox
    self.YRLabel = qt.QLabel("B/Y Diameter:")
    self.abLayout.addRow(self.YRLabel, self.YRadiusInput)
    
    self.TipSizeVirtual = qt.QLineEdit() 
    #This sets a placehoder example of what should be inputted to the line edit 
    self.TipSizeVirtual.setPlaceholderText("cm")
    #This is the help tooltip 
    self.TipSizeVirtual.toolTip = "Write size of the Active Tip in cm"
    #Name of the textbox
    self.VATipLabel = qt.QLabel("Virtual Active Tip Size:")
    self.abLayout.addRow(self.VATipLabel, self.TipSizeVirtual)
        
    #This is a push button 
    self.applyButton = qt.QPushButton()
    self.applyButton.setDefault(False)
    #This button says connect 
    self.applyButton.text = "Show Estimated Ablation Zone"
    self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.applyButton.toolTip = "Show the estimated ablation zone with the parameters added before"
    self.abLayout.addWidget(self.applyButton)
    
    #Slider for opacity of the ablation zone
    self.opacitySlider = ctk.ctkSliderWidget()
    self.opacitySlider.value = 50
    self.OSLabel = qt.QLabel("Ablation zone opacity:")
    self.abLayout.addRow(self.OSLabel, self.opacitySlider)
    
    #This is a checkbox
    self.showBox = qt.QCheckBox()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.showBox.toolTip = "Show the estimated ablation zone in the 2D image"
    self.CBLabel = qt.QLabel("Show ablation zone in 2D Ultrasound:")
    self.abLayout.addRow(self.CBLabel, self.showBox)
    
    #This is a checkbox
    self.showBox3d = qt.QCheckBox()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.showBox3d.toolTip = "Show the estimated ablation zone in the 3D image"
    self.CB3dLabel = qt.QLabel("Show ablation zone in 3D Ultrasound:")
    self.abLayout.addRow(self.CB3dLabel, self.showBox3d)
    
    
    #ABLATION PARAMETERS
    self.vpContainer = ctk.ctkCollapsibleButton()
    #This is what the button will say 
    self.vpContainer.text = "Virtual Path"
    #Thiss actually creates that button
    self.layout.addWidget(self.vpContainer)
    #This creates a variable that describes layout within this collapsible button 
    self.vpLayout = qt.QFormLayout(self.vpContainer)
    
    # self.infoLabel = qt.QLabel("EDIT VIRTUAL PATH")
    # self.abLayout.addRow(self.infoLabel)
    
    #Slider for opacity of the ablation zone
    self.SizeSliderVirtual = ctk.ctkSliderWidget()
    self.SizeSliderVirtual.maximum = 300
    self.SizeSliderVirtual.value = 150
    self.SSVLabel = qt.QLabel("Virtual path depth (mm):")
    #min and max values
    self.vpLayout.addRow(self.SSVLabel, self.SizeSliderVirtual)
    
    self.DepthLabel = qt.QLabel("Real needle depth insertion (cm):")
    self.DepthText = qt.QLabel(((self.SizeSliderVirtual.value)/10) +1)
    #self.DepthText.readOnly = True
    self.vpLayout.addRow(self.DepthLabel,self.DepthText)
    
    self.opacitySliderVirtual = ctk.ctkSliderWidget()
    self.opacitySliderVirtual.value = 100
    self.OSVLabel = qt.QLabel("Virtual path opacity:")
    self.vpLayout.addRow(self.OSVLabel, self.opacitySliderVirtual)
       
    #This is a checkbox
    self.showVBox = qt.QCheckBox()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.showVBox.toolTip = "Show the virtual path in the 2D Ultrasound"
    self.showVBox.checked = False
    self.CBVLabel = qt.QLabel("Show virtual path in 2D Ultrasound:")
    self.vpLayout.addRow(self.CBVLabel, self.showVBox)
    
    self.showVLBox = qt.QCheckBox()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.showVLBox.toolTip = "Show the virtual path EXTENSION in 3D"
    self.showVLBox.checked = True
    self.CBVLabel2 = qt.QLabel("Path EXTENSION in 3D:")
    self.vpLayout.addRow(self.CBVLabel2, self.showVLBox)
    
    #NEEDLE PARAMETERS
    self.NContainer = ctk.ctkCollapsibleButton()
    #This is what the button will say 
    self.NContainer.text = "Needle Parameters"
    #Thiss actually creates that button
    self.layout.addWidget(self.NContainer)
    #This creates a variable that describes layout within this collapsible button 
    self.NLayout = qt.QFormLayout(self.NContainer)
    
    #Type of widget 
    self.NSInput = qt.QLineEdit()
    #This sets a placehoder example of what should be inputted to the line edit 
    self.NSInput.setPlaceholderText("cm")
    #This is the help tooltip 
    self.NSInput.toolTip = "Write size of the ablation needle (applicator) cm"
    #Name of the textbox
    self.NSLabel = qt.QLabel("Ablation needle size Size:")
    self.NLayout.addRow(self.NSLabel, self.NSInput)
    
    #Type of widget 
    self.TipSizeInput = qt.QLineEdit()
    #This sets a placehoder example of what should be inputted to the line edit 
    self.TipSizeInput.setPlaceholderText("cm")
    #This is the help tooltip 
    self.TipSizeInput.toolTip = "Write size of the Active Tip in cm"
    #Name of the textbox
    self.ATipLabel = qt.QLabel("Active Tip Size:")
    self.NLayout.addRow(self.ATipLabel, self.TipSizeInput)
    
    #button --> creates needle
    self.needleButton = qt.QPushButton()
    self.needleButton.setDefault(False)
    #This button says connect 
    self.needleButton.text = "Creat Ablation Needle"
    self.needleButton.enabled = False
    #help tooltip that explains the funciton 
    self.needleButton.toolTip = "Creat an ablation needle with the parameters enter above"
    self.NLayout.addWidget(self.needleButton)    
    
    # #Slider for opacity of the ablation zone
    # self.SizeSliderVirtual2 = ctk.ctkSliderWidget()
    # self.SizeSliderVirtual2.maximum = 400
    # self.SizeSliderVirtual2.value = 0
    # self.SSVLabel2 = qt.QLabel("Virtual path size in mm:")
    # #min and max values
    # self.NLayout.addRow(self.SSVLabel2, self.SizeSliderVirtual2)
       
    self.showBoxNeedle = qt.QCheckBox()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.showBoxNeedle.toolTip = "Needle in 2D"
    self.showBoxNeedle.checked = False
    self.SBNeedleLabel = qt.QLabel("Show the needle in 2D:")
    self.NLayout.addRow(self.SBNeedleLabel, self.showBoxNeedle)
    
    self.showBoxNeedle3D = qt.QCheckBox()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.showBoxNeedle3D.toolTip = "Needle in 3D"
    self.showBoxNeedle3D.checked = False
    self.SBNeedleLabel3D = qt.QLabel("Show the needle in 3D:")
    self.NLayout.addRow(self.SBNeedleLabel3D, self.showBoxNeedle3D)
    
    #This is a checkbox
    self.showUPcones = qt.QCheckBox()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.showUPcones.toolTip = "Show direction cones"
    self.ConesLabel = qt.QLabel("Show direction cones:")
    self.NLayout.addRow(self.ConesLabel, self.showUPcones)
    
    #This is a checkbox
    self.showBoxTip = qt.QCheckBox()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.showBoxTip.toolTip = "Show the estimated ablation zone in the 2D image"
    self.CBTipLabel = qt.QLabel("Ablation zone in 2D:")
    self.NLayout.addRow(self.CBTipLabel, self.showBoxTip)
    
    #This is a checkbox
    self.showBoxTip3d = qt.QCheckBox()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.showBoxTip3d.toolTip = "Show the estimated ablation zone in the 3D image"
    self.CBTip3dLabel = qt.QLabel("Show ablation zone in 3D Ultrasound:")
    self.NLayout.addRow(self.CBTip3dLabel, self.showBoxTip3d)

    #Ablation parameters
    #ablaton zone sizes: check covidien fro cm or mm? diameter or radio? 
    #show/hide (checkbox or button?)
    #applicator tip size (active tip), write lenght --> apply to translation, last thing to do. 
    #set visitbilty in 2D, on and off checkbox. 
    
    #Data Collection
    
    #This defines which type of button you are using 
    self.DataContainer = ctk.ctkCollapsibleButton()
    #This is what the button will say 
    self.DataContainer.text = "Data Collection"
    #Thiss actually creates that button
    self.layout.addWidget(self.DataContainer)
    #This creates a variable that describes layout within this collapsible button 
    self.datalLayout = qt.QFormLayout(self.DataContainer)
    
    #This is a radiobutton
    self.tradRadiobutton = qt.QRadioButton()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.tradRadiobutton.toolTip = "Select if user is performing the Traditional approach"
    self.TradRBLabel = qt.QLabel("Traditional Approach:")
    self.datalLayout.addRow(self.TradRBLabel, self.tradRadiobutton)
    
    
    #This is a RadioButton
    self.snsRadiobutton = qt.QRadioButton()
    #self.showBox.setDefault(False)
    # self.applyButton.enabled = False
    #help tooltip that explains the funciton 
    self.snsRadiobutton.toolTip = "Select if user is using the Mini-SNS"
    self.snsRBLabel = qt.QLabel("Mini-SNS Approach:")
    self.datalLayout.addRow(self.snsRBLabel, self.snsRadiobutton)
    
    #This is a push button 
    self.CollectButton = qt.QPushButton()
    self.CollectButton.setDefault(True)
    #This button says connect 
    self.CollectButton.text = "Collect Data"
    self.CollectButton.enabled = True
    #help tooltip that explains the funciton 
    self.CollectButton.toolTip = "collect both: points and sequence"
    self.datalLayout.addWidget(self.CollectButton)
    
    #Visualization of the winddows
    
    #This defines which type of button you are using 
    self.CollContainer = ctk.ctkCollapsibleButton()
    #This is what the button will say 
    self.CollContainer.text = "Views"
    #Thiss actually creates that button
    self.layout.addWidget(self.CollContainer)
    #This creates a variable that describes layout within this collapsible button 
    self.collLayout = qt.QFormLayout(self.CollContainer)
    
    #This is a push button 
    self.rightButton = qt.QPushButton()
    self.rightButton.setDefault(True)
    #This button says connect 
    self.rightButton.text = "Set 3D View for right-handed"
    self.rightButton.enabled = True
    #help tooltip that explains the funciton 
    self.rightButton.toolTip = "Set 3D View for right-handed"
    self.collLayout.addWidget(self.rightButton)
    
    self.LeftButton = qt.QPushButton()
    self.LeftButton.setDefault(True)
    #This button says connect 
    self.LeftButton.text = "Set View for left-handed"
    self.LeftButton.enabled = True
    #help tooltip that explains the funciton 
    self.LeftButton.toolTip = "Set View for left-handed"
    self.collLayout.addWidget(self.LeftButton)
    
    self.resetButton = qt.QPushButton()
    self.resetButton.setDefault(True)
    #This button says connect 
    self.resetButton.text = "Reset windows"
    self.resetButton.enabled = True
    #help tooltip that explains the funciton 
    self.resetButton.toolTip = "Reset windows just to red and 3D"
    self.collLayout.addWidget(self.resetButton)
    
    
    #CONNECTIONS
    
    # Connections
    self.connectButton.connect('clicked(bool)', self.onConnectButtonClicked)
    self.inputIPLineEdit.connect('textChanged(QString)', self.onInputChanged)
    self.inputPortLineEdit.connect('textChanged(QString)', self.onInputChanged)
    self.imageSelector.connect('currentNodeChanged(vtkMRMLNode*)', self.onImageChanged)
    self.applyButton.connect('clicked(bool)', self.onApplyButton)
    self.depthSelector.connect('currentIndexChanged(int)', self.onDepthChange)
    self.showBox.connect('toggled(bool)', self.onCheckedBox)
    self.XRadiusInput.connect('textChanged(QString)', self.onXInputChanged)
    self.YRadiusInput.connect('textChanged(QString)', self.onYInputChanged)
    self.opacitySlider.connect("valueChanged(double)", self.onOpacityChange)
    self.showVBox.connect('toggled(bool)', self.onVCheckedBox)
    self.opacitySliderVirtual.connect("valueChanged(double)", self.onVOpacityChange)
    self.showVLBox.connect('toggled(bool)', self.onVLCheckedBox)
    self.NSInput.connect('textChanged(QString)', self.onNeedleSChanged)
    self.TipSizeInput.connect('textChanged(QString)', self.onActiveTipChanged)
    self.needleButton.connect('clicked(bool)', self.onNeddleButton)
    self.SizeSliderVirtual.connect("valueChanged(double)", self.onVirtualChange)
    # self.SizeSliderVirtual2.connect("valueChanged(double)", self.onVirtualPathChange)
    self.showBox3d.connect('toggled(bool)', self.onCheckedBox3d)
    self.showBoxTip.connect('toggled(bool)', self.onCheckedBoxTip)
    self.showBoxTip3d.connect('toggled(bool)', self.onCheckedBoxTip3d)
    self.showBoxNeedle.connect('toggled(bool)', self.onCheckedBoxNeedle)
    self.showBoxNeedle3D.connect('toggled(bool)', self.onCheckedBoxNeedle3D)
    self.showUPcones.connect('toggled(bool)', self.onConesCheckedBox)
    self.rightButton.connect('clicked(bool)', self.onCollectButton)
    self.LeftButton.connect('clicked(bool)', self.onleftButton)
    #new additions
    self.tradRadiobutton.connect('toggled(bool)', self.onCheckedTrad)
    self.snsRadiobutton.connect('toggled(bool)', self.onCheckedSNS)
    self.CollectButton.connect('clicked(bool)', self.ondataButton)
        
    self.sceneObserverTag = slicer.mrmlScene.AddObserver(slicer.mrmlScene.NodeAddedEvent, self.onNodeAdded)
    
  @vtk.calldata_type(vtk.VTK_OBJECT)
  def onNodeAdded(self, caller, event, callData):
    if type(callData) is slicer.vtkMRMLSequenceBrowserNode:
      if self.connectorNode is None:
        self.inputIPLineEdit.hide() 
        self.inputPortLineEdit.hide() 
        #self.IPLabel.hide()
        #self.portLabel.hide()
        #self.recordContainer.hide() 
        self.connectButton.hide() 
        self.connectCheck = 1 

  def cleanup(self):
    """
    Called when the application closes and the module widget is destroyed.
    """
    self.removeObservers()

  def enter(self):
    """
    Called each time the user opens this module.
    """
    # Make sure parameter node exists and observed
    #self.initializeParameterNode()

  def exit(self):
    """
    Called each time the user opens a different module.
    """
    # Do not react to parameter node changes (GUI wlil be updated when the user enters into the module)
    self.removeObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self.updateGUIFromParameterNode)

  def onSceneStartClose(self, caller, event):
    """
    Called just before the scene is closed.
    """
    # Parameter node will be reset, do not use it anymore
    self.setParameterNode(None)

  def onSceneEndClose(self, caller, event):
    """
    Called just after the scene is closed.
    """
    # If this module is shown while the scene is closed then recreate a new parameter node immediately
    if self.parent.isEntered:
      self.initializeParameterNode()

  def initializeParameterNode(self):
    """
    Ensure parameter node exists and observed.
    """
    # Parameter node stores all user choices in parameter values, node selections, etc.
    # so that when the scene is saved and reloaded, these settings are restored.

    self.setParameterNode(self.logic.getParameterNode())

    # Select default input nodes if nothing is selected yet to save a few clicks for the user
    if not self._parameterNode.GetNodeReference("InputVolume"):
      firstVolumeNode = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLScalarVolumeNode")
      if firstVolumeNode:
        self._parameterNode.SetNodeReferenceID("InputVolume", firstVolumeNode.GetID())

  def setParameterNode(self, inputParameterNode):
    """
    Set and observe parameter node.
    Observation is needed because when the parameter node is changed then the GUI must be updated immediately.
    """

    if inputParameterNode:
      self.logic.setDefaultParameters(inputParameterNode)

    # Unobserve previously selected parameter node and add an observer to the newly selected.
    # Changes of parameter node are observed so that whenever parameters are changed by a script or any other module
    # those are reflected immediately in the GUI.
    if self._parameterNode is not None:
      self.removeObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self.updateGUIFromParameterNode)
    self._parameterNode = inputParameterNode
    if self._parameterNode is not None:
      self.addObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self.updateGUIFromParameterNode)

    # Initial GUI update
    self.updateGUIFromParameterNode()

  def updateGUIFromParameterNode(self, caller=None, event=None):
    """
    This method is called whenever parameter node is changed.
    The module GUI is updated to show the current state of the parameter node.
    """

    if self._parameterNode is None or self._updatingGUIFromParameterNode:
      return

    # Make sure GUI changes do not call updateParameterNodeFromGUI (it could cause infinite loop)
    self._updatingGUIFromParameterNode = True

  def updateParameterNodeFromGUI(self, caller=None, event=None):
    """
    This method is called when the user makes any change in the GUI.
    The changes are saved into the parameter node (so that they are restored when the scene is saved and loaded).
    """
    
  def onConnectButtonClicked(self):
    # Creates a connector Node
    if self.connectorNode is None:
      if self.connectCheck == 1: 
        if self.imageNode or self.transformNode is None: 
          if self.imageNode is None: 
            print('Please select an US volume')
      else:
        self.connectorNode = slicer.vtkMRMLIGTLConnectorNode()
        # Adds this node to the scene, not there is no need for self here as it is its own node
        slicer.mrmlScene.AddNode(self.connectorNode)
        # Configures the connector
        self.connectorNode.SetTypeClient(self.inputIPLineEdit.text, int(self.inputPortLineEdit.text))
        self.connectorNode.Start()
        self.connectButton.text = "Disconnect"
        print('Connected to plus server')
        self.count = 1
        self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe6)
        self.imageSelector.enabled = True
        print(self.count)
    else:
      if self.connectorNode.GetState() == 2:
        # Connected
        self.connectorNode.Stop()
        self.connectButton.text = "Connect"
        print('Disconnected from plus server')
        self.count = 0
        print(self.count)
        if self.imageSelector.currentNode() is None: 
          if self.imageNode is None: 
            print('Please select an US volume')
        if self.imageNode is not None:
          #self.numFid = self.numFid + 1 
          #self.numFidLabel.setText(str(self.numFid))
          #slicer.modules.markups.logic().StartPlaceMode(0)
          #self.markupAddedObserverTag = self.fiducialNode.AddObserver(slicer.vtkMRMLMarkupsNode.MarkupAddedEvent, self.onMarkupAdded)
          # self.onMarkupAdded(self.fiducialNode, slicer.vtkMRMLMarkupsNode.MarkupAddedEvent)
          slicer.app.layoutManager().sliceWidget('Red').setCursor(qt.QCursor(2))
      else:
        # This starts the connection
        self.connectorNode.Start()
        self.connectButton.text = "Disconnect"

    
  def onInputChanged(self, string): #good
    if slicer.mrmlScene.GetNodesByClass("vtkMRMLSequenceNode").GetNumberOfItems() == 0:
      if re.match("\d{1,3}\.\d{1,3}\.\d{1,3}[^0-9]", self.inputIPLineEdit.text) and self.inputPortLineEdit.text != "" and int(self.inputPortLineEdit.text) > 0 and int(self.inputPortLineEdit.text) <= 65535:
        self.connectButton.enabled = True
        if self.connectorNode is not None:
          self.connectorNode.SetTypeClient(self.inputIPLineEdit.text, int(self.inputPortLineEdit.text))
      else:
        self.connectButton.enabled = False
        
  def onDepthChange(self):
    #print("test")
    #Show in 3D view
    self.red =  slicer.mrmlScene.GetNodeByID('vtkMRMLSliceNodeRed')
    self.red.SetSliceVisible(1)    
    self.depthTest = self.depthSelector.currentIndex
    if self.depthSelector.currentIndex == 0:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe6)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 6")
    elif self.depthSelector.currentIndex == 1:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe7)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 7")
    elif self.depthSelector.currentIndex == 2:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe8)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 8")
    elif self.depthSelector.currentIndex == 3:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe9)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 9")
    elif self.depthSelector.currentIndex == 4:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe10)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 10")
    elif self.depthSelector.currentIndex == 5:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe11)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 11")
    elif self.depthSelector.currentIndex == 6:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe12)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 12")
    elif self.depthSelector.currentIndex == 7:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe13)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 13")
    elif self.depthSelector.currentIndex == 8:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe14)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 14")
    elif self.depthSelector.currentIndex == 9:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe15)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 15")
    elif self.depthSelector.currentIndex == 10:
      self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe16)
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      self.layoutManager = slicer.app.layoutManager()
      self.threeDWidget = self.layoutManager.threeDWidget(0)
      self.threeDView = self.threeDWidget.threeDView()
      self.threeDView.resetFocalPoint()
      print("Depth = 16")
    # elif self.depthSelector.currentIndex == 11: #--------------------------------------------------------adjust for specific time, uncommment when new calibration for these depths is obtained
      # self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe17)
      # slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      # self.layoutManager = slicer.app.layoutManager()
      # self.threeDWidget = self.layoutManager.threeDWidget(0)
      # self.threeDView = self.threeDWidget.threeDView()
      # self.threeDView.resetFocalPoint()
      # print("Depth = 17")
    # elif self.depthSelector.currentIndex == 12:
      # self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe18)
      # slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      # self.layoutManager = slicer.app.layoutManager()
      # self.threeDWidget = self.layoutManager.threeDWidget(0)
      # self.threeDView = self.threeDWidget.threeDView()
      # self.threeDView.resetFocalPoint()
      # print("Depth = 18")
    # elif self.depthSelector.currentIndex == 13:
      # self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe19)
      # slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      # self.layoutManager = slicer.app.layoutManager()
      # self.threeDWidget = self.layoutManager.threeDWidget(0)
      # self.threeDView = self.threeDWidget.threeDView()
      # self.threeDView.resetFocalPoint()
      # print("Depth = 19")
    # elif self.depthSelector.currentIndex == 14:
      # self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe20)
      # slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      # self.layoutManager = slicer.app.layoutManager()
      # self.threeDWidget = self.layoutManager.threeDWidget(0)
      # self.threeDView = self.threeDWidget.threeDView()
      # self.threeDView.resetFocalPoint()
      # print("Depth = 20")
    else:
      print("Depth = other")    

  def onApplyButton(self):
    if self.AZcount == 0:
      print("Ablation Zone displayed")
      self.ellips.SetXRadius(self.xradio)
      self.ellips.SetYRadius(self.yradio)
      self.ellips.SetZRadius(self.xradio)
      self.ellips2.SetXRadius(self.yradio)
      self.ellips2.SetYRadius(self.xradio)
      self.ellips2.SetZRadius(self.yradio)
      self.ellipsSource.SetParametricFunction(self.ellips)
      self.ellipsSource2.SetParametricFunction(self.ellips2)
      self.ellipsSource3.SetParametricFunction(self.ellips2)
      self.ellipsSource.Update()
      self.ellipsSource2.Update()
      self.ellipsSource3.Update()
      self.ABZone = self.modelsLogic.AddModel(self.ellipsSource.GetOutput())
      self.ABZoneinTip = self.modelsLogic.AddModel(self.ellipsSource2.GetOutput())
      self.ABZoneinTipLenght = self.modelsLogic.AddModel(self.ellipsSource3.GetOutput())
      self.ABZone.SetName('Ablation_Zone')
      self.ABZoneinTip.SetName('Ablation_Zone_needle')
      self.ABZoneinTipLenght.SetName('AZ_needle_Length')
      self.modelDisplayNode4 = self.ABZone.GetDisplayNode()
      self.modelDisplayNode7 = self.ABZoneinTip.GetDisplayNode()
      self.modelDisplayNode10 = self.ABZoneinTipLenght.GetDisplayNode()
      self.modelDisplayNode4.SetColor(0.13,0.87,0.745)
      self.modelDisplayNode4.SetOpacity(0.5)
      self.modelDisplayNode4.SetRepresentation(1)
      self.modelDisplayNode7.SetColor(1,0.78,0.129)
      self.modelDisplayNode7.SetOpacity(0.5)
      self.modelDisplayNode7.SetRepresentation(1)
      self.modelDisplayNode7.SetVisibility(False)
      self.modelDisplayNode10.SetColor(1,0.78,0.129)
      self.modelDisplayNode10.SetOpacity(0.5)
      self.modelDisplayNode10.SetRepresentation(1)
      self.modelDisplayNode10.SetVisibility(False)
      self.ABZone.SetAndObserveTransformNodeID(self.AblationTransformNode.GetID())
      self.Vactivesize = ((float(self.TipSizeVirtual.text))*10)/2 
      self.needleModel4 = slicer.modules.createmodels.logic().CreateNeedle(self.Vactivesize, 1, 2.5, False) 
      self.needleModel4.SetName('Virtual_ActiveTip') 
      self.modelDisplayNode13 = self.needleModel4.GetDisplayNode() 
      self.modelDisplayNode13.SetColor(0.60,0.50,0.83)
      self.VActiveTipPos.DeepCopy((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, self.Vactivesize, 0, 0, 0, 1 ))
      self.VATPTransformNode.SetMatrixTransformToParent(self.VActiveTipPos) 
      self.VATPTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID()) 
      self.needleModel4.SetAndObserveTransformNodeID(self.VATPTransformNode.GetID()) 
      self.AZcount = 1
      self.applyButton.text = "Update Estimated Ablation Zone"
    else: 
      self.ellips.SetXRadius(self.xradio)
      self.ellips.SetYRadius(self.yradio)
      self.ellips.SetZRadius(self.xradio)
      self.ellips2.SetXRadius(self.yradio)
      self.ellips2.SetYRadius(self.xradio)
      self.ellips2.SetZRadius(self.yradio)
      self.ellipsSource.Update()
      self.ellipsSource2.Update()
      self.ellipsSource3.Update()
      
    #SET OPACITY 50%
    #Get it to guiders transform

  def onCheckedBox(self): 
    if self.showBox.checked:
     self.modelDisplayNode4.SetSliceIntersectionVisibility(True) #2D visualization
     self.modelDisplayNode4.SetSliceIntersectionThickness(2)
    else:
     self.modelDisplayNode4.SetSliceIntersectionVisibility(False)
     
  def onCheckedBox3d(self):
    if self.showBox3d.checked:
     self.modelDisplayNode4.SetVisibility(True)
    else:
     self.modelDisplayNode4.SetVisibility(False)
     
  def onCheckedTrad(self):
    if self.tradRadiobutton.checked:
     print("Traditional apporach")
     self.modelDisplayNode1.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode5.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode8.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode9.SetSliceIntersectionVisibility(False)
     self.sequenceNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSequenceBrowserNode")
     #Creat each sequence node as a VTKSeq node
     self.NeedleSequence = slicer.vtkMRMLSequenceNode()
     self.PhantomCTSequence = slicer.vtkMRMLSequenceNode()
     self.ActiveTipSequence = slicer.vtkMRMLSequenceNode()
     self.ImageSequence = slicer.vtkMRMLSequenceNode()
     self.ProbeSequence = slicer.vtkMRMLSequenceNode()
     #Add each sequence node to the scene
     slicer.mrmlScene.AddNode(self.sequenceNode) #Main browser sequence
     slicer.mrmlScene.AddNode(self.NeedleSequence)
     slicer.mrmlScene.AddNode(self.PhantomCTSequence)
     slicer.mrmlScene.AddNode(self.ActiveTipSequence)
     slicer.mrmlScene.AddNode(self.ImageSequence)
     slicer.mrmlScene.AddNode(self.ProbeSequence)
     #Make each sequence node sychonize so it can be recorded
     self.sequenceNode.AddSynchronizedSequenceNode(self.NeedleSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.PhantomCTSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.ActiveTipSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.ImageSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.ProbeSequence) 
     #Creat proxy nodes and attach existing transform nodes in the scene and then to the sequences node created priviosly
     self.NeedleProxy = self.sequenceNode.AddProxyNode(self.ServerNeedleToTracker, self.NeedleSequence, False)
     self.PhantomCTTrackProxy = self.sequenceNode.AddProxyNode(self.PhantomNode, self.PhantomCTSequence, False)
     self.ActiveTipProxy = self.sequenceNode.AddProxyNode(self.ATPTransformNode, self.ActiveTipSequence, False)
     self.ImageProxy = self.sequenceNode.AddProxyNode(self.imageNode, self.ImageSequence, False)
     self.Probe2TrackProxy = self.sequenceNode.AddProxyNode(self.ServerProbeToTracker, self.ProbeSequence, False)
     #Name in scene for each sequence node
     self.sequenceNode.SetName('SequenceBrowSNS_Trad_Approach') #Main browser sequence
     self.NeedleSequence.SetName('Needle2Track_seq_')
     self.PhantomCTSequence.SetName('PhantomCT2Track_seq_')
     self.ActiveTipSequence.SetName('ActiveTip_seq_')
     self.ImageSequence.SetName('Image_seq_')
     self.ProbeSequence.SetName('Probe2Track_seq_')
     #Make recording enable for each sequence node -- allowing recording or snapshots   
     self.sequenceNode.SetRecording(self.NeedleSequence, True)
     self.sequenceNode.SetRecording(self.PhantomCTSequence, True)
     self.sequenceNode.SetRecording(self.ActiveTipSequence, True)
     self.sequenceNode.SetRecording(self.ImageSequence, True)
     self.sequenceNode.SetRecording(self.ProbeSequence, True)
     print("Sequences added!")
     
  def onCheckedSNS(self):
    if self.snsRadiobutton.checked:
     print("Mini-SNS")
     self.modelDisplayNode1.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode5.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode8.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode9.SetSliceIntersectionVisibility(False)
     self.sequenceNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSequenceBrowserNode")
     #Creat each sequence node as a VTKSeq node
     self.GuiderSequence = slicer.vtkMRMLSequenceNode()
     self.Guider2TrackSequence = slicer.vtkMRMLSequenceNode()
     self.NeedleSequence = slicer.vtkMRMLSequenceNode()
     self.PhantomCTSequence = slicer.vtkMRMLSequenceNode()
     self.ActiveTipSequence = slicer.vtkMRMLSequenceNode()
     self.VActiveTipSequence = slicer.vtkMRMLSequenceNode()
     self.ImageSequence = slicer.vtkMRMLSequenceNode()
     self.ProbeSequence = slicer.vtkMRMLSequenceNode()
     #Add each sequence node to the scene
     slicer.mrmlScene.AddNode(self.sequenceNode) #Main browser sequence
     slicer.mrmlScene.AddNode(self.GuiderSequence)
     slicer.mrmlScene.AddNode(self.Guider2TrackSequence)
     slicer.mrmlScene.AddNode(self.NeedleSequence)
     slicer.mrmlScene.AddNode(self.PhantomCTSequence)
     slicer.mrmlScene.AddNode(self.ActiveTipSequence)
     slicer.mrmlScene.AddNode(self.VActiveTipSequence)
     slicer.mrmlScene.AddNode(self.ImageSequence)
     slicer.mrmlScene.AddNode(self.ProbeSequence)
     #Make each sequence node sychonize so it can be recorded
     self.sequenceNode.AddSynchronizedSequenceNode(self.GuiderSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.Guider2TrackSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.NeedleSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.PhantomCTSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.ActiveTipSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.VActiveTipSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.ImageSequence) 
     self.sequenceNode.AddSynchronizedSequenceNode(self.ProbeSequence) 
     #Creat proxy nodes and attach existing transform nodes in the scene and then to the sequences node created priviosly
     self.NeedleProxy = self.sequenceNode.AddProxyNode(self.ServerNeedleToTracker, self.NeedleSequence, False)
     self.GuiderProxy = self.sequenceNode.AddProxyNode(self.GuiderTransformNode, self.GuiderSequence, False)
     self.Guider2TrackProxy = self.sequenceNode.AddProxyNode(self.ServerGuiderToTracker, self.Guider2TrackSequence, False)
     self.PhantomCTTrackProxy = self.sequenceNode.AddProxyNode(self.PhantomNode, self.PhantomCTSequence, False)
     self.ActiveTipProxy = self.sequenceNode.AddProxyNode(self.ATPTransformNode, self.ActiveTipSequence, False)
     self.VActiveTipProxy = self.sequenceNode.AddProxyNode(self.VATPTransformNode, self.VActiveTipSequence, False)
     self.ImageProxy = self.sequenceNode.AddProxyNode(self.imageNode, self.ImageSequence, False)
     self.Probe2TrackProxy = self.sequenceNode.AddProxyNode(self.ServerProbeToTracker, self.ProbeSequence, False)
     #Name in scene for each sequence node
     self.sequenceNode.SetName('SequenceBrowSNS_SNSApproach') #Main browser sequence
     self.GuiderSequence.SetName('GuiderCalib_seq_')
     self.Guider2TrackSequence.SetName('GuiderToTracker_seq_')
     self.NeedleSequence.SetName('Needle2Track_seq_')
     self.PhantomCTSequence.SetName('PhantomCT2Track_seq_')
     self.ActiveTipSequence.SetName('ActiveTip_seq_')
     self.VActiveTipSequence.SetName('VirtualActiveTip_seq_')
     self.ImageSequence.SetName('Image_seq_')
     self.ProbeSequence.SetName('Probe2Track_seq_')
     #Make recording enable for each sequence node -- allowing recording or snapshots
     self.sequenceNode.SetRecording(self.GuiderSequence, True)
     self.sequenceNode.SetRecording(self.Guider2TrackSequence, True)      
     self.sequenceNode.SetRecording(self.NeedleSequence, True)
     self.sequenceNode.SetRecording(self.PhantomCTSequence, True)
     self.sequenceNode.SetRecording(self.ActiveTipSequence, True)
     self.sequenceNode.SetRecording(self.VActiveTipSequence, True)
     self.sequenceNode.SetRecording(self.ImageSequence, True)
     self.sequenceNode.SetRecording(self.ProbeSequence, True)
     print("Sequences added!")
    
     
  def ondataButton(self): #add sequence savings
    if self.snsRadiobutton.checked:
        if self.countSNS == 0:
            print("Test mini-SNS")
            self.sns_points = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode")
            self.sns_points.SetName('SNS_points')
            self.snsPointList = slicer.util.getNode('SNS_points')
            self.snsMarkupDisNode = self.snsPointList.GetDisplayNode()
            self.snsMarkupDisNode.SetVisibility(False)
            self.GuiderTransformNode.GetMatrixTransformToWorld(self.GuiderTip)
            self.X_GuiderTip = self.GuiderTip.GetElement(0,3)
            self.Y_GuiderTip = self.GuiderTip.GetElement(1,3)
            self.Z_GuiderTip = self.GuiderTip.GetElement(2,3)
            self.VATPTransformNode.GetMatrixTransformToWorld(self.Guidervirtual_AT)
            self.X_Guidervirtual_AT = self.Guidervirtual_AT.GetElement(0,3)
            self.Y_Guidervirtual_AT = self.Guidervirtual_AT.GetElement(1,3)
            self.Z_Guidervirtual_AT = self.Guidervirtual_AT.GetElement(2,3)
            self.NeedleTransformNode.GetMatrixTransformToWorld(self.NeedleTip)
            self.X_NeedleTip = self.NeedleTip.GetElement(0,3)
            self.Y_NeedleTip = self.NeedleTip.GetElement(1,3)
            self.Z_NeedleTip = self.NeedleTip.GetElement(2,3)
            self.ATPTransformNode.GetMatrixTransformToWorld(self.Needle_AT)
            self.X_Needle_AT = self.Needle_AT.GetElement(0,3)
            self.Y_Needle_AT = self.Needle_AT.GetElement(1,3)
            self.Z_Needle_AT = self.Needle_AT.GetElement(2,3)
            self.snsPointList.AddFiducial(self.X_GuiderTip, self.Y_GuiderTip, self.Z_GuiderTip,'SNS_VirtualTip_'+str(self.countSNS))
            self.snsPointList.AddFiducial(self.X_Guidervirtual_AT, self.Y_Guidervirtual_AT, self.Z_Guidervirtual_AT,'SNS_Virtual_A-Tip_'+str(self.countSNS))
            self.snsPointList.AddFiducial(self.X_NeedleTip, self.Y_NeedleTip, self.Z_NeedleTip,'SNS_Needle_Tip_'+str(self.countSNS))
            self.snsPointList.AddFiducial(self.X_Needle_AT, self.Y_Needle_AT, self.Z_Needle_AT,'SNS_Needle_A-Tip_'+str(self.countSNS))
            print('Guider tip',self.X_GuiderTip, self.Y_GuiderTip, self.Z_GuiderTip)
            print('Guider Active tip',self.X_Guidervirtual_AT, self.Y_Guidervirtual_AT, self.Z_Guidervirtual_AT)
            print('Needle tip',self.X_NeedleTip, self.Y_NeedleTip, self.Z_NeedleTip)
            print('Needle Active tip',self.X_Needle_AT, self.Y_Needle_AT, self.Z_Needle_AT)
            self.countSNS = self.countSNS + 1
            #phantom matrix
            self.PhantomNode = slicer.util.getNode('PhantomCTToTracker')
            self.connectorNode.RegisterOutgoingMRMLNode(self.PhantomNode)
            self.PhantomNode.GetMatrixTransformToWorld(self.PhantomRegist)
            self.PhantomRegist2.DeepCopy(self.PhantomRegist)
            self.PhantomRegNode.SetMatrixTransformToParent(self.PhantomRegist2)
            #print('PhantomREGNODE stuff:',self.PhantomRegNode)
            #print('PhantomNODE stuff:',self.PhantomNode)
            #self.PhantomRegist.GetElement(
        else:
            self.GuiderTransformNode.GetMatrixTransformToWorld(self.GuiderTip)
            self.X_GuiderTip = self.GuiderTip.GetElement(0,3)
            self.Y_GuiderTip = self.GuiderTip.GetElement(1,3)
            self.Z_GuiderTip = self.GuiderTip.GetElement(2,3)
            self.VATPTransformNode.GetMatrixTransformToWorld(self.Guidervirtual_AT)
            self.X_Guidervirtual_AT = self.Guidervirtual_AT.GetElement(0,3)
            self.Y_Guidervirtual_AT = self.Guidervirtual_AT.GetElement(1,3)
            self.Z_Guidervirtual_AT = self.Guidervirtual_AT.GetElement(2,3)
            self.NeedleTransformNode.GetMatrixTransformToWorld(self.NeedleTip)
            self.X_NeedleTip = self.NeedleTip.GetElement(0,3)
            self.Y_NeedleTip = self.NeedleTip.GetElement(1,3)
            self.Z_NeedleTip = self.NeedleTip.GetElement(2,3)
            self.ATPTransformNode.GetMatrixTransformToWorld(self.Needle_AT)
            self.X_Needle_AT = self.Needle_AT.GetElement(0,3)
            self.Y_Needle_AT = self.Needle_AT.GetElement(1,3)
            self.Z_Needle_AT = self.Needle_AT.GetElement(2,3)
            self.snsPointList.AddFiducial(self.X_GuiderTip, self.Y_GuiderTip, self.Z_GuiderTip,'SNS_VirtualTip_'+str(self.countSNS))
            self.snsPointList.AddFiducial(self.X_Guidervirtual_AT, self.Y_Guidervirtual_AT, self.Z_Guidervirtual_AT,'SNS_Virtual_ATip_'+str(self.countSNS))
            self.snsPointList.AddFiducial(self.X_NeedleTip, self.Y_NeedleTip, self.Z_NeedleTip,'SNS_Needle_Tip_'+str(self.countSNS))
            self.snsPointList.AddFiducial(self.X_Needle_AT, self.Y_Needle_AT, self.Z_Needle_AT,'SNS_Needle_A-Tip_'+str(self.countSNS))
            print('Guider tip',self.X_GuiderTip, self.Y_GuiderTip, self.Z_GuiderTip)
            print('Guider Active tip',self.X_Guidervirtual_AT, self.Y_Guidervirtual_AT, self.Z_Guidervirtual_AT)
            print('Needle tip',self.X_NeedleTip, self.Y_NeedleTip, self.Z_NeedleTip)
            print('Needle Active tip',self.X_Needle_AT, self.Y_Needle_AT, self.Z_Needle_AT)
            self.countSNS = self.countSNS + 1
            print(self.countSNS)
            #PhantomPart
            self.PhantomNode = slicer.util.getNode('PhantomCTToTracker')
            self.connectorNode.RegisterOutgoingMRMLNode(self.PhantomNode)
            self.PhantomNode.GetMatrixTransformToWorld(self.PhantomRegist)
            self.PhantomRegist2.DeepCopy(self.PhantomRegist)
            self.PhantomRegNode.SetMatrixTransformToParent(self.PhantomRegist2)
            #print('PhantomREGNODE stuff:',self.PhantomRegNode)
            #print('PhantomNODE stuff:',self.PhantomNode)
    elif self.tradRadiobutton.checked:
        if self.countTrad == 0:
            print("Test traditional")
            self.trad_points = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode")
            self.trad_points.SetName('Trad_points')
            self.tradPointList = slicer.util.getNode('Trad_points')
            self.tradMarkupDisNode = self.tradPointList.GetDisplayNode()
            self.tradMarkupDisNode.SetVisibility(False)
            self.NeedleTransformNode.GetMatrixTransformToWorld(self.NeedleTip)
            self.X_NeedleTip = self.NeedleTip.GetElement(0,3)
            self.Y_NeedleTip = self.NeedleTip.GetElement(1,3)
            self.Z_NeedleTip = self.NeedleTip.GetElement(2,3)
            self.ATPTransformNode.GetMatrixTransformToWorld(self.Needle_AT)
            self.X_Needle_AT = self.Needle_AT.GetElement(0,3)
            self.Y_Needle_AT = self.Needle_AT.GetElement(1,3)
            self.Z_Needle_AT = self.Needle_AT.GetElement(2,3)
            self.tradPointList.AddFiducial(self.X_NeedleTip, self.Y_NeedleTip, self.Z_NeedleTip,'T_Needle_Tip_'+str(self.countTrad))
            self.tradPointList.AddFiducial(self.X_Needle_AT, self.Y_Needle_AT, self.Z_Needle_AT,'T_Needle_A-Tip_'+str(self.countTrad))
            print('Needle tip',self.X_NeedleTip, self.Y_NeedleTip, self.Z_NeedleTip)
            print('Needle Active tip',self.X_Needle_AT, self.Y_Needle_AT, self.Z_Needle_AT)
            self.countTrad = self.countTrad + 1
            #PhantomPart
            self.PhantomNode = slicer.util.getNode('PhantomCTToTracker')
            self.connectorNode.RegisterOutgoingMRMLNode(self.PhantomNode)
            self.PhantomNode.GetMatrixTransformToWorld(self.PhantomRegist)
            self.PhantomRegist2.DeepCopy(self.PhantomRegist)
            self.PhantomRegNode.SetMatrixTransformToParent(self.PhantomRegist2)
            #print('PhantomREGNODE stuff:',self.PhantomRegNode)
            #print('PhantomNODE stuff:',self.PhantomNode)
        else:
            self.NeedleTransformNode.GetMatrixTransformToWorld(self.NeedleTip)
            self.X_NeedleTip = self.NeedleTip.GetElement(0,3)
            self.Y_NeedleTip = self.NeedleTip.GetElement(1,3)
            self.Z_NeedleTip = self.NeedleTip.GetElement(2,3)
            self.ATPTransformNode.GetMatrixTransformToWorld(self.Needle_AT)
            self.X_Needle_AT = self.Needle_AT.GetElement(0,3)
            self.Y_Needle_AT = self.Needle_AT.GetElement(1,3)
            self.Z_Needle_AT = self.Needle_AT.GetElement(2,3)
            self.tradPointList.AddFiducial(self.X_NeedleTip, self.Y_NeedleTip, self.Z_NeedleTip,'T_Needle_Tip_'+str(self.countTrad))
            self.tradPointList.AddFiducial(self.X_Needle_AT, self.Y_Needle_AT, self.Z_Needle_AT,'T_Needle_A-Tip_'+str(self.countTrad))
            print('Needle tip',self.X_NeedleTip, self.Y_NeedleTip, self.Z_NeedleTip)
            print('Needle Active tip',self.X_Needle_AT, self.Y_Needle_AT, self.Z_Needle_AT)
            self.countTrad = self.countTrad + 1
            print(self.countTrad)
            #PhantomPart
            self.PhantomNode = slicer.util.getNode('PhantomCTToTracker')
            self.connectorNode.RegisterOutgoingMRMLNode(self.PhantomNode)
            self.PhantomNode.GetMatrixTransformToWorld(self.PhantomRegist)
            self.PhantomRegist2.DeepCopy(self.PhantomRegist)
            self.PhantomRegNode.SetMatrixTransformToParent(self.PhantomRegist2)
            #print('PhantomREGNODE stuff:',self.PhantomRegNode)
            #print('PhantomNODE stuff:',self.PhantomNode)
    else:
     print("Please select an approach")
     
  def onCheckedBoxTip(self):
    if self.showBoxTip.checked:
     self.modelDisplayNode7.SetSliceIntersectionVisibility(True) #2D visualization
     self.modelDisplayNode7.SetSliceIntersectionThickness(2)
    else:
     self.modelDisplayNode7.SetSliceIntersectionVisibility(False)
     
  def onCheckedBoxTip3d(self):
    if self.showBoxTip3d.checked:
     self.modelDisplayNode7.SetVisibility(True)
    else:
     self.modelDisplayNode7.SetVisibility(False)
     
  def onCheckedBoxNeedle(self):
    if self.showBoxNeedle.checked:
     self.modelDisplayNode1.SetSliceIntersectionVisibility(True)
     self.modelDisplayNode5.SetSliceIntersectionVisibility(True)
     self.modelDisplayNode8.SetSliceIntersectionVisibility(True)
     self.modelDisplayNode9.SetSliceIntersectionVisibility(True)
    else:
     self.modelDisplayNode1.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode5.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode8.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode9.SetSliceIntersectionVisibility(False)
     
  def onCheckedBoxNeedle3D(self): #needle and atributes
    if self.showBoxNeedle3D.checked:
     self.modelDisplayNode1.SetVisibility(True)
     self.modelDisplayNode5.SetVisibility(True)
     self.modelDisplayNode8.SetVisibility(True)
     self.modelDisplayNode9.SetVisibility(True)
    else:
     self.modelDisplayNode1.SetVisibility(False)
     self.modelDisplayNode5.SetVisibility(False)
     self.modelDisplayNode8.SetVisibility(False)
     self.modelDisplayNode9.SetVisibility(False)

  def onVCheckedBox(self):
    if self.showVBox.checked:
     self.modelDisplayNode.SetSliceIntersectionVisibility(True) #2D visualization
     self.modelDisplayNode13.SetSliceIntersectionVisibility(True)
    else:
     self.modelDisplayNode.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode13.SetSliceIntersectionVisibility(False)
       
  def onVLCheckedBox(self):
    if self.showVLBox.checked:
     self.modelDisplayNode6.SetVisibility(True) #3D visualization
    else:
     self.modelDisplayNode6.SetVisibility(False)

  def onConesCheckedBox(self):
    if self.showUPcones.checked:
     self.modelDisplayNode11.SetVisibility3D(True) #3D visualization
     self.modelDisplayNode12.SetVisibility3D(True)
     self.modelDisplayNode11.SetSliceIntersectionVisibility(True) #2D Visualization
     self.modelDisplayNode12.SetSliceIntersectionVisibility(True)
    else:
     self.modelDisplayNode11.SetVisibility3D(False)
     self.modelDisplayNode12.SetVisibility3D(False)
     self.modelDisplayNode11.SetSliceIntersectionVisibility(False)
     self.modelDisplayNode12.SetSliceIntersectionVisibility(False)
  
  def onOpacityChange(self):
    print("Opacity is:",self.opacitySlider.value)
    self.opacityValue = ((self.opacitySlider.value)/100)
    self.modelDisplayNode4.SetOpacity(self.opacityValue)
  
  def onVOpacityChange(self):
    print("Virtual Path Opacity is:",self.opacitySliderVirtual.value)
    self.vopacityValue = ((self.opacitySliderVirtual.value)/100)
    self.modelDisplayNode.SetOpacity(self.vopacityValue)
    self.modelDisplayNode13.SetOpacity(self.vopacityValue)
    
  def onVirtualChange(self): #----------------------------------------------------------------------------------------Change the calibration self.GuiderCalib.DeepCopy for your own calibration
   if self.SizeSliderVirtual.value >= 0 and self.SizeSliderVirtual.value < 10:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0508, -14.6465, 0, 1, -0.0837, -8.2392, 0, 0, 0.9952,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is 0.5")
   elif self.SizeSliderVirtual.value >= 10 and self.SizeSliderVirtual.value < 20:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0508, -14.6465, 0, 1, -0.0837, -8.2392, 0, 0, 0.9952,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 1")
   elif self.SizeSliderVirtual.value >= 20 and self.SizeSliderVirtual.value < 30:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0508, -14.6465, 0, 1, -0.0837, -8.2392, 0, 0, 0.9952,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 2")
   elif self.SizeSliderVirtual.value >= 30 and self.SizeSliderVirtual.value < 40:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0508, -14.6465, 0, 1, -0.0837, -8.2392, 0, 0, 0.9952,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth iis around 3")
   elif self.SizeSliderVirtual.value >= 40 and self.SizeSliderVirtual.value < 50:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0508, -14.6465, 0, 1, -0.0837, -8.2392, 0, 0, 0.9952,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 4")
   elif self.SizeSliderVirtual.value >= 50 and self.SizeSliderVirtual.value < 60:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0508, -14.6465, 0, 1, -0.0837, -8.2392, 0, 0, 0.9952,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 5")
   elif self.SizeSliderVirtual.value >= 60 and self.SizeSliderVirtual.value < 70:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0524, -14.1356, 0, 1, -0.0861, -8.9283, 0, 0, 0.9949,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 6")
   elif self.SizeSliderVirtual.value >= 70 and self.SizeSliderVirtual.value < 80:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0501, -13.7018, 0, 1, -0.0863, -9.9109, 0, 0, 0.995,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 +((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 7")
   elif self.SizeSliderVirtual.value >= 80 and self.SizeSliderVirtual.value < 90:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0383, -14.0254, 0, 1, -0.0819, -10.5992, 0, 0, 0.9959,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 8")
   elif self.SizeSliderVirtual.value >= 90 and self.SizeSliderVirtual.value < 100:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0404, -13.6171, 0, 1, -0.0831, -11.2248, 0, 0, 0.9957,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 9")
   elif self.SizeSliderVirtual.value >= 100 and self.SizeSliderVirtual.value < 110:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0471, -12.6995, 0, 1, -0.0783, -12.1047, 0, 0, 0.9958,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 10")
   elif self.SizeSliderVirtual.value >= 110 and self.SizeSliderVirtual.value < 120:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.06, -10.8116, 0, 1, -0.0897, -13.5649, 0, 0, 0.9942,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 11")
   elif self.SizeSliderVirtual.value >= 120 and self.SizeSliderVirtual.value < 130:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0551, -10.7565, 0, 1, -0.0919, -14.6594, 0, 0, 0.9942,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 12")
   elif self.SizeSliderVirtual.value >= 130 and self.SizeSliderVirtual.value < 140:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0558, -10.1956, 0, 1, -0.09, -15.4051, 0, 0, 0.9944,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 13")
   elif self.SizeSliderVirtual.value >= 140 and self.SizeSliderVirtual.value < 150:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0572, -9.3938, 0, 1, -0.0889, -16.1635, 0, 0, 0.9944,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 14")
   elif self.SizeSliderVirtual.value >= 150 and self.SizeSliderVirtual.value < 160:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0587, -8.5889, 0, 1, -0.0878, -16.948, 0, 0, 0.9944,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 15")
   elif self.SizeSliderVirtual.value >= 160 and self.SizeSliderVirtual.value < 170:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0587, -8.5889, 0, 1, -0.0878, -16.948, 0, 0, 0.9944,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 16")
   elif self.SizeSliderVirtual.value >= 170 and self.SizeSliderVirtual.value < 180:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0587, -8.5889, 0, 1, -0.0878, -16.948, 0, 0, 0.9944,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 17")
   elif self.SizeSliderVirtual.value >= 180 and self.SizeSliderVirtual.value < 190:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0587, -8.5889, 0, 1, -0.0878, -16.948, 0, 0, 0.9944,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 18")
   elif self.SizeSliderVirtual.value >= 190 and self.SizeSliderVirtual.value < 200:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0587, -8.5889, 0, 1, -0.0878, -16.948, 0, 0, 0.9944,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 + ((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is around 19")
   else:
     self.VirtualLengthValue = ((self.SizeSliderVirtual.value)) 
     self.GuiderCalib.DeepCopy((1, 0, 0.0587, -8.5889, 0, 1, -0.0878, -16.948, 0, 0, 0.9944,self.VirtualLengthValue, 0,0,0,1))
     self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
     self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
     self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
     self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
     self.DepthText.setText(((self.SizeSliderVirtual.value)/10) +1 +((self.Vactivesize)/10))
     print("DEPTH IS",self.DepthText.text)
     print("depth is more 20")
  
  
  def onXInputChanged(self):
    self.radiusXParameter = 1
    self.xradio = (int(self.XRadiusInput.text))/2
    self.yradio2 = (int(self.XRadiusInput.text))/2
    print("X Radio:", self.xradio)
    
    if self.radiusXParameter == 1 and self.radiusYParameter == 1:
     print("activate!")
     self.applyButton.enabled = True
    # else:
     # print("nha!")
  
  def onYInputChanged(self):
    self.radiusYParameter = 1
    self.yradio = (int(self.YRadiusInput.text))/2
    self.xradio2 = (int(self.YRadiusInput.text))/2
    print("Y Radio:", self.yradio)
    
    if self.radiusXParameter == 1 and self.radiusYParameter == 1:
     print("activate!")
     self.applyButton.enabled = True

  def onNeedleSChanged(self):
    self.NScount = 1
    self.needlesize = (int(self.NSInput.text))*10
    if self.NScount == 1 and self.TScount == 1:
     print("Creat Needle!")
     self.needleButton.enabled = True
  
  def onActiveTipChanged(self): 
    self.TScount = 1
    self.activesize = -(float(self.TipSizeInput.text))*10
    self.ABZCenter = (self.activesize)/2
    
    self.ActiveTipPos.DeepCopy((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, self.activesize, 0, 0, 0, 1 ))
    self.ablationCenter.DeepCopy((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, self.ABZCenter, 0, 0, 0, 1 ))
    if self.NScount == 1 and self.TScount == 1:
     print("Creat Needle!")
     self.needleButton.enabled = True
  
  def onNeddleButton(self):
    if self.needlecreated == 0:
     self.needleModel1 = slicer.modules.createmodels.logic().CreateNeedle(self.needlesize, 1, 2.5, False)
     self.needleModel1.SetName('Applicator')
     self.modelDisplayNode1 = self.needleModel1.GetDisplayNode()
     self.modelDisplayNode1.SetColor(1,0.78,0.129)
    
     self.activetipModel = slicer.modules.createmodels.logic().CreateSphere(1.5)
     self.activetipModel.SetName('Active Tip')
     self.modelDisplayNode5 = self.activetipModel.GetDisplayNode()
     self.modelDisplayNode5.SetColor(1,0,0)
     
     self.centertipModel = slicer.modules.createmodels.logic().CreateSphere(2)
     self.centertipModel.SetName('End Tip')
     self.modelDisplayNode8 = self.centertipModel.GetDisplayNode()
     self.modelDisplayNode8.SetColor(1,.5,0)
    
     self.ATPTransformNode.SetMatrixTransformToParent(self.ActiveTipPos)
     self.ABCenterTransformNode.SetMatrixTransformToParent(self.ablationCenter)
     self.ServerNeedleToTracker = slicer.util.getNode('NeedleToTracker')
     self.connectorNode.RegisterOutgoingMRMLNode(self.ServerNeedleToTracker)
     self.NeedleTransformNode.SetAndObserveTransformNodeID(self.ServerNeedleToTracker.GetID())
     self.ATPTransformNode.SetAndObserveTransformNodeID(self.NeedleTransformNode.GetID())
     self.ABCenterTransformNode.SetAndObserveTransformNodeID(self.NeedleTransformNode.GetID())
     self.activetipModel.SetAndObserveTransformNodeID(self.ATPTransformNode.GetID())
     self.centertipModel.SetAndObserveTransformNodeID(self.ABCenterTransformNode.GetID())
     self.needleModel1.SetAndObserveTransformNodeID(self.NeedleTransformNode.GetID())
     self.needlecreated = 1
     self.NSInput.setReadOnly(True)
     self.TipSizeInput.setReadOnly(True)
     self.needleButton.text = "ERASE Ablation Needle Model"
     self.ABZoneinTip.SetAndObserveTransformNodeID(self.ABCenterTransformNode.GetID())
     self.coneDown2.SetAndObserveTransformNodeID(self.NeedleTransformNode.GetID())
     self.coneUp2.SetAndObserveTransformNodeID(self.NeedleTransformNode.GetID())
     self.modelDisplayNode9.SetVisibility(True)
     self.modelDisplayNode9.SetSliceIntersectionVisibility(True)
     self.modelDisplayNode9.SetSliceIntersectionThickness(1)
    else:
     self.NSInput.setReadOnly(False)
     self.TipSizeInput.setReadOnly(False)
     slicer.mrmlScene.RemoveNode(self.needleModel1)
     slicer.mrmlScene.RemoveNode(self.activetipModel)
     slicer.mrmlScene.RemoveNode(self.centertipModel)
     self.needleButton.text = "Creat Ablation Needle"
     self.needlecreated = 0
     self.modelDisplayNode9.SetVisibility(False)
     

  def onImageChanged(self):
    print('Testing')
    if self.imageNode is not None:
      # Unparent
      self.imageNode.SetAndObserveTransformNodeID(None)
      self.imageNode = None
    self.imageNode = self.imageSelector.currentNode()
    if self.imageNode is None: 
      print('Please select an US volume')
    else: 
      self.imageNode.GetDisplayNode().SetAutoWindowLevel(0)
      self.imageNode.GetDisplayNode().SetWindowLevelMinMax(0,120)
      self.imageNode.SetName('Image_Probe') 
      slicer.app.layoutManager().sliceWidget('Red').sliceLogic().GetSliceCompositeNode().SetBackgroundVolumeID(self.imageSelector.currentNode().GetID())
      # Configure volume reslice driver, transverse
      self.resliceLogic.SetDriverForSlice(self.imageNode.GetID(), slicer.mrmlScene.GetNodeByID('vtkMRMLSliceNodeRed'))
      self.resliceLogic.SetModeForSlice(self.resliceLogic.MODE_TRANSVERSE, slicer.mrmlScene.GetNodeByID('vtkMRMLSliceNodeRed'))
      #slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      
      #self.outputRegistrationTransformNode.SetMatrixTransformToParent(self.imageToProbe)
      self.ProbeOriTransformNode.SetMatrixTransformToParent(self.ProbeOri)
      self.clampOriTransformNode.SetMatrixTransformToParent(self.ClampOri)
      self.GuiderTransformNode.SetMatrixTransformToParent(self.GuiderCalib)
      self.AblationTransformNode.SetMatrixTransformToParent(self.ablationOri)
      self.ATPTransformNode.SetMatrixTransformToParent(self.ablationOri)
      self.VlengthTransformNode.SetMatrixTransformToParent(self.VirtualLenght)
      self.VlengthTransformNode2.SetMatrixTransformToParent(self.VirtualLenght2)
      self.VATPTransformNode.SetMatrixTransformToParent(self.VActiveTipPos) #---------------------------------------------------------------> Added

    #Assing new transforms to broadcasting data
      self.ServerProbeToTracker = slicer.util.getNode('ProbeToTracker')
      self.connectorNode.RegisterOutgoingMRMLNode(self.ServerProbeToTracker)
      self.ServerGuiderToTracker = slicer.util.getNode('GuiderToTracker')
      self.connectorNode.RegisterOutgoingMRMLNode(self.ServerGuiderToTracker)
      self.PhantomNode = slicer.util.getNode('PhantomCTToTracker')
      self.connectorNode.RegisterOutgoingMRMLNode(self.PhantomNode)
      self.PhantomNode.GetMatrixTransformToWorld(self.PhantomRegist)
      self.PhantomRegist2.DeepCopy(self.PhantomRegist)
      self.PhantomRegNode.SetMatrixTransformToParent(self.PhantomRegist2)
    
    #Attached models to broadcasting data, and then to calibration transforms
      self.outputRegistrationTransformNode.SetAndObserveTransformNodeID(self.ServerProbeToTracker.GetID())
      self.ProbeOriTransformNode.SetAndObserveTransformNodeID(self.ServerProbeToTracker.GetID())
      self.clampOriTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
      self.GuiderTransformNode.SetAndObserveTransformNodeID(self.ServerGuiderToTracker.GetID())
      self.AblationTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
      self.VlengthTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
      self.VlengthTransformNode2.SetAndObserveTransformNodeID(self.NeedleTransformNode.GetID())
      self.imageNode.SetAndObserveTransformNodeID(self.outputRegistrationTransformNode.GetID())
      self.probeModel.SetAndObserveTransformNodeID(self.ProbeOriTransformNode.GetID())
      self.needleModel.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID())
      self.cubeModel.SetAndObserveTransformNodeID(self.clampOriTransformNode.GetID())
      self.VATPTransformNode.SetAndObserveTransformNodeID(self.GuiderTransformNode.GetID()) # -------------------------------------------------> Added
      self.needleModel2.SetAndObserveTransformNodeID(self.VlengthTransformNode.GetID())
      self.needleModel3.SetAndObserveTransformNodeID(self.VlengthTransformNode2.GetID())
      self.needleModel4.SetAndObserveTransformNodeID(self.VATPTransformNode.GetID()) # ---------------------------------------------------------> Added
     
      
      self.modelDisplayNode9.SetVisibility(False)
      
      slicer.app.layoutManager().sliceWidget("Red").sliceController().fitSliceToBackground()
      
      self.depthSelector.enabled = True
      
      
  def onCollectButton(self):
    print("reset camera for Rigth-handed")
    self.renderer = slicer.app.layoutManager().threeDWidget(0).threeDView().renderWindow().GetRenderers().GetFirstRenderer()
    self.renderer.GetActiveCamera().SetPosition(418.6117055622191, -351.5318862908058, -350.3357286476671)
    self.renderer.GetActiveCamera().SetFocalPoint(-4.27843934428398, -37.48080689884759, -257.38792512794953)
    self.renderer.GetActiveCamera().SetViewUp(-0.15744829015104156, 0.0793139512503643, -0.9843370017761033)
    print("done?")
    self.TipPosition = slicer.modules.collectpoints.logic().AddPoint()
  
  def onleftButton(self):
    print("reset camera for left-handed")
    self.renderer = slicer.app.layoutManager().threeDWidget(0).threeDView().renderWindow().GetRenderers().GetFirstRenderer()
    self.renderer.GetActiveCamera().SetPosition(404.95243099730885, 323.0370329287611, -264.4823381530451)
    self.renderer.GetActiveCamera().SetFocalPoint(-18.12008312350317, -4.187762574977388, -258.3970847918655)
    self.renderer.GetActiveCamera().SetViewUp(0.015405184203184149, -0.03849808979553929, -0.9991399188210632)
    print("done?")

#
# SNS1Logic
#

class SNS1Logic(ScriptedLoadableModuleLogic):
  """This class should implement all the actual
  computation done by your module.  The interface
  should be such that other python code can import
  this class and make use of the functionality without
  requiring an instance of the Widget.
  Uses ScriptedLoadableModuleLogic base class, available at:
  https://github.com/Slicer/Slicer/blob/master/Base/Python/slicer/ScriptedLoadableModule.py
  """


#
# SNS1Test
#

class SNS1Test(ScriptedLoadableModuleTest):
  """
  This is the test case for your scripted module.
  Uses ScriptedLoadableModuleTest base class, available at:
  https://github.com/Slicer/Slicer/blob/master/Base/Python/slicer/ScriptedLoadableModule.py
  """

  def setUp(self):
    """ Do whatever is needed to reset the state - typically a scene clear will be enough.
    """
    slicer.mrmlScene.Clear()

  def runTest(self):
    """Run as few or as many tests as needed here.
    """
    self.setUp()
    self.test_SNS11()

  def test_SNS11(self):
    """ Ideally you should have several levels of tests.  At the lowest level
    tests should exercise the functionality of the logic with different inputs
    (both valid and invalid).  At higher levels your tests should emulate the
    way the user would interact with your code and confirm that it still works
    the way you intended.
    One of the most important features of the tests is that it should alert other
    developers when their changes will have an impact on the behavior of your
    module.  For example, if a developer removes a feature that you depend on,
    your test should break so they know that the feature is needed.
    """
