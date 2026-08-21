// Prism core + the languages the Kubernetes lessons use. `yaml` is the primary
// language — every manifest (Pods, Deployments, Services, ConfigMaps…) is YAML.
// `bash` covers kubectl commands and shell setup. `json` covers API objects and
// `kubectl get -o json` output. Plain `text` fences (cluster output, tables,
// tree diagrams) are left unhighlighted.
import Prism from 'prismjs';
import 'prismjs/components/prism-yaml';
import 'prismjs/components/prism-bash';
import 'prismjs/components/prism-json';
import 'prismjs/themes/prism-tomorrow.css';

export default Prism;
