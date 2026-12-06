// TEST DOUBLE ONLY. No WebGL, no pixels, no GPU timing.
class Vector {constructor(){this.x=this.y=this.z=0}set(x,y,z){Object.assign(this,{x,y,z});return this}toArray(){return [this.x,this.y,this.z]}}
class Obj {constructor(){this.children=[];this.position=new Vector();this.rotation=new Vector()}add(o){this.children.push(o)}traverse(fn){fn(this);for(const c of this.children)c.traverse(fn)}}
export class Scene extends Obj{}; export class Group extends Obj{};
export class Color{constructor(n){this.n=n}setHex(n){this.n=n}getHex(){return this.n}}
export class HemisphereLight extends Obj{};
export class DirectionalLight extends Obj{constructor(){super();this.shadow={mapSize:{set(){}},camera:{}}}}
class Geometry{dispose(){this.disposed=true}}
export class PlaneGeometry extends Geometry{};export class BoxGeometry extends Geometry{};
export class SphereGeometry extends Geometry{constructor(radius,widthSegments,heightSegments){super();this.parameters={radius,widthSegments,heightSegments}}}
export class MeshStandardMaterial{constructor(p){Object.assign(this,p);this.color=new Color(p.color)}dispose(){this.disposed=true}}
export class Mesh extends Obj{constructor(g,m){super();this.geometry=g;this.material=m}}
export class PerspectiveCamera extends Obj{updateProjectionMatrix(){}lookAt(){}}
export const PCFSoftShadowMap=2;
export class WebGLRenderer{constructor(){this.domElement=document.createElement('canvas');this.shadowMap={};this.domElement.dataset.testDouble='true'}setPixelRatio(){}setSize(w,h){if(this.domElement.width!==w)this.domElement.width=w;if(this.domElement.height!==h)this.domElement.height=h}render(){}}
